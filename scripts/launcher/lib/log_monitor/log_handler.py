#
# Copyright (C) 2019  Red Hat, Inc.
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# the GNU General Public License v.2, or (at your option) any later version.
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY expressed or implied, including the implied warranties of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General
# Public License for more details.  You should have received a copy of the
# GNU General Public License along with this program; if not, write to the
# Free Software Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
# 02110-1301, USA.  Any Red Hat trademarks that are incorporated in the
# source code or documentation are not subject to the GNU General Public
# License and may only be used or replicated with the express permission of
# Red Hat, Inc.
#
# Red Hat Author(s): Vendula Poncova <vponcova@redhat.com>
#
from pylorax.monitor import LogRequestHandler


class VirtualLogRequestHandler(LogRequestHandler):

    def __init__(self, *args, expected_exceptions=(), **kwargs):
        self._expected_exceptions = expected_exceptions
        self._traceback_headers = {}
        self._expected_causes = {}
        super().__init__(*args, **kwargs)

    # Specify the error lines you want to ignore.
    ignored_simple_tests = [
        # shadow-utils CRIT messages, gh1061 BZ2265291
        ":shadow: unknown configuration item ",

        # Non critical error blocking the installation.
        "CRIT systemd-coredump:",

        # Based on the bug #1886809, it is a non critical error.
        "CRIT mdadm:DegradedArray event detected",

        # Ignore deprecated kernel drivers
        "CRIT kernel:Warning: Deprecated Driver is detected: ",

        # Ignore known Gdk errors in RDP
        # TODO: Remove when https://issues.redhat.com/browse/RHEL-40884 is fixed
        "Gdk-#033[1;35mCRITICAL#033",

        # Ignore a call trace during debugging.
        # Ignoring permanently for gh768.
        # https://github.com/rhinstaller/kickstart-tests/issues/768
        "Call Trace:"
    ]

    # Specify error lines you want to add on top
    # of the default ones contained in Lorax
    simple_tests = LogRequestHandler.simple_tests + [
        "CRIT",
        "Payload setup error:",
        "Out of memory:",
        "Would you like to ignore this and continue with installation?",
        "Some packages, groups or modules are broken, the installation will be aborted.",
        "Error in POSTIN scriptlet in rpm package",
        "Error in POSTTRANS scriptlet in rpm package"
        "Error in <unknown> scriptlet in rpm package"
        "Transaction check error:",
        "Stream was not specified for a module",
        "Modular dependency problem:",  # broken module
        "The following problem occurred on line",  # kickstart parsing error
        "storage configuration failed:",
        "Not enough space in file systems for the current software selection.",
        "anabot.service: Failed with result 'exit-code'.",
    ]

    def iserror(self, line):

        # Skip ignored simple tests.
        for t in self.ignored_simple_tests:
            if t in line:
                return

        if self._expected_exceptions and self._check_anaconda_traceback(line):
            return

        super().iserror(line)

    def _check_anaconda_traceback(self, line):
        """Defer each module's traceback header until we see its exception."""
        fields = line.split(maxsplit=2)
        if len(fields) != 3:
            return False

        source, _, message = fields[2].partition(":")
        if not source.startswith("org.fedoraproject.Anaconda."):
            return False

        if message == "The above exception was the direct cause of the following exception:":
            if source in self._expected_causes:
                self._expected_causes[source] = True
            return False

        if message.endswith("Traceback (most recent call last):"):
            previous = self._traceback_headers.get(source)
            if previous:
                super().iserror(previous[0])
            expected_cause = self._expected_causes.pop(source, False)
            self._traceback_headers[source] = (line, expected_cause)
            return True

        # Stack frames are indented; the exception type at the end is not.
        if source in self._traceback_headers and message and not message[0].isspace():
            header, expected_cause = self._traceback_headers.pop(source)
            error_type = message.partition(":")[0]
            if error_type in self._expected_exceptions:
                # Only the explicit direct-cause line links this to the next traceback.
                self._expected_causes[source] = False
            elif not (expected_cause and error_type == "pyanaconda.errors.HandledInstallationError"):
                super().iserror(header)

        return False

    def finish(self):
        # A truncated traceback is not an expected exception.
        if self._traceback_headers and not self.server.log_error:
            header, _ = next(iter(self._traceback_headers.values()))
            super().iserror(header)
        super().finish()
