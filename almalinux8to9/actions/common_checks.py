# Copyright 1999 - 2026. WebPros International GmbH. All rights reserved.

import subprocess
import typing

from pleskdistup.common import action, dist, rpm


class AssertDistroIsAlmaLinux9(action.CheckAction):
    def __init__(self) -> None:
        self.name = "checking if distro is AlmaLinux 9"
        self.description = "You are running a distribution other than AlmaLinux 9. The finalization stage can only be started on AlmaLinux 9."

    def _do_check(self) -> bool:
        return dist.get_distro() == dist.AlmaLinux("9")


class AssertRedHatKernelInstalled(action.CheckAction):
    def __init__(self) -> None:
        self.name = "checking if the Red Hat kernel is installed"
        self.description = """No Red Hat signed kernel is installed.
\tTo proceed with the conversion, install a kernel by running:
\t- 'yum install kernel kernel-tools kernel-tools-libs'
\tAfter installing the kernel fix the grub configuration by calling:
\t- `grub2-set-default 'AlmaLinux (newly_installed_kernel_version) 8 (Core)'`
\t- `grub2-mkconfig -o /boot/grub2/grub.cfg`
\t- `reboot`
"""

    def _do_check(self) -> bool:
        redhat_kernel_packages = subprocess.check_output(
            [
                "/usr/bin/rpm", "-q", "-a", "kernel", "kernel-rt"
            ], universal_newlines=True
        ).splitlines()
        return len(redhat_kernel_packages) > 0


class AssertNoOldRPMSignatures(action.CheckAction):
    _fail_for_plesk_packages: bool

    def __init__(self, fail_for_plesk_packages: bool = True):
        self._fail_for_plesk_packages = fail_for_plesk_packages
        self.name = "checking if all RPMs have modern SHA256 signing"
        self.description = "There are packages which are signed with old methods.\n\t"

    @classmethod
    def _could_be_leftover_package(cls, pkg_name: str, include_php: bool = False) -> bool:
        return ((pkg_name.startswith('plesk-php') if include_php else False) or
                (pkg_name.startswith('plesk-') and not pkg_name.startswith('plesk-php')) or
                pkg_name.startswith('psa-') or
                pkg_name.startswith('sw-') or
                (pkg_name.startswith('pp') and pkg_name.endswith('-bootstrapper')))

    def _do_check(self) -> bool:
        packs = rpm.get_packages_with_sign_method('DSA/SHA1')
        if not packs:
            return True

        plesk_packs = []
        other_packs = []
        for name, ver in packs:
            if self._could_be_leftover_package(name):
                plesk_packs.append((name, ver))
            else:
                other_packs.append((name, ver))

        if self._fail_for_plesk_packages and plesk_packs:
            self.description += "- Found Plesk packages: autoremove those by passing '--rm-sha1-plesk-packages'\n\t"
        if not other_packs and not self._fail_for_plesk_packages:
            return True
        if other_packs:
            self.description += "- Consider remove/reinstall:\n\t\t{}".format(
                ' '.join([f"{name}-{ver}" for name, ver in other_packs]))
        return False

