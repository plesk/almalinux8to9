# Copyright 1999 - 2026. WebPros International GmbH. All rights reserved.

import os
import subprocess

from pleskdistup.common import action, log, packages, systemd, util

PLESK_BIN = "/usr/sbin/plesk"
IFMNG_CMD = [PLESK_BIN, "sbin", "ifmng"]
NMSTATECTL_BIN = "/usr/bin/nmstatectl"
NM_SERVICE = "NetworkManager.service"


class SwitchIfmngToNetworkManager(action.ActiveAction):
    """
    Leapp forces NetworkManager but Plesk ifcfg defaults to sysconfig, so set it.
    """

    def __init__(self) -> None:
        self.name = "switch Plesk ifmng to NetworkManager backend"

    def _prepare_action(self) -> action.ActionResult:
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        current = util.logged_check_call([*IFMNG_CMD, "--get-manager"]).strip()
        if current and current != "sysconfig":
            log.info(f"ifmng network manager is already set to {current!r}, leaving it as is")
            return action.ActionResult()

        if not systemd.is_service_active(NM_SERVICE):
            log.warn(f"{NM_SERVICE} is not active, ifmng network manager is not changed")
            return action.ActionResult()

        if not os.path.isfile(NMSTATECTL_BIN):
            packages.install_packages(["nmstate"])

        try:
            util.logged_check_call([*IFMNG_CMD, "--set-manager", "networkmanager"])
        except subprocess.CalledProcessError:
            log.warn("Unable to switch ifmng to the networkmanager backend. "
                     "Run `plesk bin ifmng --set-manager networkmanager` manually.")

        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()

    def estimate_post_time(self) -> int:
        return 10
