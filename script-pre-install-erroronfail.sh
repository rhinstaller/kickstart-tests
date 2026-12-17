#!/bin/bash
#
# Copyright (C) 2026  Red Hat, Inc.
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# the GNU General Public License v.2, or (at your option) any later version.
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY EXPRESSED OR IMPLIED, INCLUDING THE IMPLIED WARRANTIES OF
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General
# Public License for more details.  You should have received a copy of the
# GNU General Public License along with this program; if not, write to the
# Free Software Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
# 02110-1301, USA.  Any Red Hat trademarks that are incorporated in the
# source code or documentation are not subject to the GNU General Public
# License and may only be used or replicated with the express permission of
# Red Hat, Inc.
#
# Red Hat Author(s): Adam Kankovsky <akankovs@redhat.com>

# RHEL 9/10 wait at the fatal error dialog even in non-interactive mode.
# Ignore unused variable parsed out by tooling scripts as test tags metadata
# shellcheck disable=SC2034
TESTTYPE="ksscript textui skip-on-rhel-9 skip-on-rhel-10"

. ${KSTESTDIR}/functions.sh

expected_anaconda_exceptions() {
    echo "pyanaconda.modules.common.errors.runtime.ScriptError"
}

validate() {
    local logfile="$1/virt-install.log"
    local status=0

    if ! grep -Fq "Error code 42 running the kickstart script" "${logfile}"; then
        echo '*** ERROR: The failing %pre-install script did not report exit code 42.'
        status=1
    fi

    if ! grep -Eq "There was an error running the kickstart script at line [0-9]+\. +This is a fatal error and installation will be aborted\." "${logfile}"; then
        echo '*** ERROR: Anaconda did not report a fatal script error.'
        status=1
    fi

    if grep -Fq "PRE_INSTALL_AFTER_FAILURE_RAN" "${logfile}"; then
        echo '*** ERROR: A %pre-install script ran after the fatal script error.'
        status=1
    fi

    return ${status}
}
