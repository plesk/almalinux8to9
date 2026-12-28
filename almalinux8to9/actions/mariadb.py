# Copyright 1999 - 2026. WebPros International GmbH. All rights reserved.

import typing
from functools import partial

from pleskdistup.common import action, leapp_configs, files, log, mariadb, rpm
from pleskdistup.actions.packages import RemoveReplacePackages
from .common import get_adapted_repository


MARIADB_VERSION_ON_ALMA = mariadb.MariaDBVersion("10.3.39")
KNOWN_MARIADB_REPO_FILES = [
    "mariadb.repo",
    "mariadb10.repo",
    "cl-mysql.repo"
]
MARIADB_PACKMAP: typing.Dict[str, str] = {
    "MariaDB-client": '',
    "MariaDB-client-compat": '',
    "MariaDB-compat": '',
    "MariaDB-common": '',
    "MariaDB-server": '',
    "MariaDB-server-compat": '',
    "MariaDB-shared:": ''
}


def _find_mariadb_repo_files() -> typing.List[str]:
    return files.find_files_case_insensitive("/etc/yum.repos.d", KNOWN_MARIADB_REPO_FILES)


def _is_governor_mariadb_installed() -> bool:
    if not mariadb.is_mariadb_installed() and not mariadb.is_mysql_installed():
        return False

    repofiles = _find_mariadb_repo_files()
    for repofile in repofiles:
        for repo in rpm.extract_repodata(repofile):
            if repo.url and "repo.almalinux.com" in repo.url and ("cl-mariadb" in repo.url or "cl-mysql" in repo.url):
                return True

    return False


class UpdateModernMariadb(RemoveReplacePackages):
    def __init__(self) -> None:
        super().__init__(
            {"perl-DBD-MySQL": "perl-DBD-MariaDB"},
            "/usr/local/psa/var/almalinux8to9/dist-upgrader-mariadb.list",
            "update modern MariaDB")

    def _is_required(self) -> bool:
        return (
            mariadb.is_mariadb_installed()
            and mariadb.get_installed_mariadb_version() > MARIADB_VERSION_ON_ALMA
            and not _is_governor_mariadb_installed()
        )

    def _prepare_action(self) -> action.ActionResult:
        repofiles = _find_mariadb_repo_files()
        if len(repofiles) == 0:
            raise Exception("Mariadb installed from unknown repository."
                            "Please check the '{}' file is present".format(
                                "/etc/yum.repos.d/mariadb.repo"))

        log.debug("Add MariaDB repository files '{}' mapping into leapp vendor directory".format(repofiles[0]))
        for repofile in repofiles:
            leapp_configs.create_leapp_vendor_repository_adoption(
                repofile,
                do_adapt_repository=partial(get_adapted_repository, keep_id=False),
                distro="almalinux", source_major_version="8", target_major_version="9",
            )

        return super()._prepare_action()

    def _post_action(self) -> action.ActionResult:
        repofiles = _find_mariadb_repo_files()
        if len(repofiles) == 0:
            return action.ActionResult()

        for repofile in repofiles:
            leapp_configs.adopt_repositories(
                repofile,
                do_adapt_repository=partial(get_adapted_repository, keep_id=True))

        return super()._post_action()

    def estimate_prepare_time(self) -> int:
        return 30

    def estimate_post_time(self) -> int:
        return 60
