"""Self-hosted workflow and toolchain regression checks, including on non-Linux developer machines."""
from pathlib import Path
import os
import contextlib
import importlib.util
import subprocess
import re
import tempfile
import unittest
from unittest.mock import patch

import runner


REPO = Path(__file__).resolve().parents[3]
WORKFLOWS = REPO / ".github/workflows"
PR_GUARD = "github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository"
EXEC = "/opt/nesp/venv/bin/python3 -I "


_spec = importlib.util.spec_from_file_location("loopback", REPO / ".claude/skills/verify-nesp/scripts/loopback.py")
node = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(node)


class LoopbackTest(unittest.TestCase):
    def test_invalid_port_or_slot(self):
        with patch.dict(os.environ, NESP_SLOT="ci1"):
            for port in ["-1", "0", "65536", "8080/", "01234", "x"]:
                with self.assertRaises(ValueError):
                    node.choose_port(port)
        for slot in ("", "ci0", "ci5", "testnet", "ci1 extra"):
            with patch.dict(os.environ, NESP_SLOT=slot), self.assertRaises(ValueError):
                node.choose_port()

    def test_linux_listener_must_be_same_row_and_exact_endpoint(self):
        def check(output):
            with patch.object(node.sys, "platform", "linux"), patch.object(
                    node.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, output)):
                return node.owns_listener(12, 8100)
        row = 'LISTEN 0 128 127.0.0.1:8100 0.0.0.0:* users:(("anvil",pid=12,fd=8))'
        self.assertTrue(check(row))
        self.assertFalse(check(row.replace("pid=12", "pid=123")))
        self.assertFalse(check(row.replace("127.0.0.1", "0.0.0.0")))
        self.assertFalse(check(row.replace(":8100", ":8101") + "\n" + row.replace("pid=12", "pid=21")))

    def test_node_mismatch_stops_before_use(self):
        for chain, owners in [("84532", [True]), ("31337", [True, False])]:
            with patch.object(node.os, "kill"), patch.object(node, "owns_listener", side_effect=owners), \
                    patch.object(node.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, chain)), \
                    self.assertRaises(RuntimeError):
                node.wait_for_node(1234, 8100, 31337)

    def test_parallel_anvil_owners(self):
        # No transaction or account calls. Keep all four listeners alive together.
        with contextlib.ExitStack() as stack:
            nodes = []
            for number, chain in enumerate((31337, 84532, 31337, 84532), start=1):
                with patch.dict(os.environ, NESP_SLOT=f"ci{number}"):
                    port = node.choose_port()
                proc = stack.enter_context(subprocess.Popen(
                    ["anvil", "--host", node.HOST, "--port", str(port), "--chain-id", str(chain), "--silent"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
                stack.callback(proc.terminate)
                node.wait_for_node(proc.pid, port, chain)
                nodes.append((proc.pid, port))
            self.assertEqual(len({port for _, port in nodes}), 4)
            for i, (pid, port) in enumerate(nodes):
                self.assertTrue(node.owns_listener(pid, port))
                self.assertFalse(node.owns_listener(nodes[(i + 1) % len(nodes)][0], port))
            with patch.dict(os.environ, NESP_SLOT="ci1"), self.assertRaises(OSError):
                node.choose_port(str(nodes[0][1]))


class RunnerTest(unittest.TestCase):
    def test_pin_and_elf(self):
        with tempfile.TemporaryDirectory() as directory:
            tool = Path(directory) / "sample"
            tool.touch(mode=0o755)
            for machine, translated in [(183, False), (62, True)]:
                tool.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + machine.to_bytes(2, "little"))
                with patch.dict(runner.PINS, {tool: runner.digest(tool)}):
                    with patch.object(runner, "BUILD", tool if translated else Path("other")):
                        runner.pinned(tool)
                    with patch.object(runner, "BUILD", Path("other") if translated else tool):
                        with self.assertRaisesRegex(ValueError, "architecture"):
                            runner.pinned(tool)
                    tool.write_bytes(b"changed")
                    with self.assertRaisesRegex(ValueError, "SHA-256"):
                        runner.pinned(tool)

    def test_platform_mismatch_fails_before_tools(self):
        with patch.object(runner.sys, "platform", "linux"), patch.object(runner.platform, "machine", return_value="x86_64"):
            with self.assertRaisesRegex(ValueError, "ARM64"):
                runner.verify("all")
        with patch.object(runner.sys, "platform", "linux"), patch.object(runner.platform, "machine", return_value="aarch64"), \
                patch.object(runner.platform, "freedesktop_os_release", return_value={"ID": "ubuntu", "VERSION_ID": "22.04"}):
            with self.assertRaisesRegex(ValueError, "24.04"):
                runner.verify("formal")

    def test_pinned_compiler_split(self):
        # Validate the environment exported to downstream processes without
        # attempting to execute a Linux binary on a developer workstation.
        account = tempfile.TemporaryDirectory()
        self.addCleanup(account.cleanup)
        home = patch.object(runner.Path, "home", return_value=Path(account.name))
        home.start()
        self.addCleanup(home.stop)
        release = {"ID": "ubuntu", "VERSION_ID": "24.04"}
        with patch.object(runner.sys, "platform", "linux"), patch.object(runner.sys, "version_info", (3, 12)), \
                patch.object(runner.sys, "prefix", str(runner.ENV)), \
                patch.object(runner.platform, "machine", return_value="aarch64"), \
                patch.object(runner.platform, "freedesktop_os_release", return_value=release), \
                patch.object(runner.shutil, "which", side_effect=lambda n: "/usr/bin/" + n), \
                patch.object(runner, "pinned") as pins, patch.object(runner, "version"):
            chain = runner.verify("chain")
            self.assertEqual(chain["FOUNDRY_SOLC"], "/opt/nesp/bin/solc-0.8.24")
            self.assertEqual(chain["FOUNDRY_OFFLINE"], "true")
            self.assertNotIn("SOLC", chain)
            pins.assert_any_call(runner.BUILD)
            self.assertNotIn("FOUNDRY_SOLC", runner.verify("state"))
            with patch.dict(runner.MODES, {"formal": {"chc"}}):
                self.assertEqual(runner.verify("formal")["SOLC"], "/opt/nesp/bin/solc-0.8.31")
            pins.assert_any_call(runner.CHC)

    def test_checkout_identity(self):
        with patch.dict(os.environ, GITHUB_SHA="a"*40, NESP_SELECTED_SOURCE="b"*40):
            def check(mode, *outputs):
                with patch.object(runner.subprocess, "check_output", side_effect=outputs):
                    runner.checkout(mode)
            check("sign", "a"*40, "b"*40)
            check("build", "a"*40, "false")
            with self.assertRaisesRegex(ValueError, "adapter"):
                check("sign", "b"*40)
            with self.assertRaisesRegex(ValueError, "checkout"):
                check("sign", "a"*40, "a"*40)
            with self.assertRaisesRegex(ValueError, "checkout"):
                check("formal", "b"*40)
            with self.assertRaisesRegex(ValueError, "history"):
                check("build", "a"*40, "true")

    def test_checkout_environment_and_tlc(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            jar = tmp / "tlc.jar"
            jar.write_bytes(b"test fixture")
            prev = Path.cwd()
            self.addCleanup(os.chdir, prev)
            os.chdir(tmp)
            context = dict(RUNNER_OS="Linux", RUNNER_ARCH="ARM64", RUNNER_TEMP=directory,
                           GITHUB_PATH=str(tmp / "paths"), GITHUB_ENV=str(tmp / "env"))
            with patch.dict(os.environ, context), patch.object(runner, "checkout"), \
                    patch.object(runner, "JAR", jar), patch.dict(runner.PINS, {jar: runner.digest(jar)}):
                runner.export("build", {"FOUNDRY_SOLC": str(runner.BUILD)})
                self.assertEqual((tmp / "paths").read_text().splitlines(), [str(runner.BIN), str(runner.ENV / "bin")])
                values = dict(line.split("=", 1) for line in (tmp / "env").read_text().splitlines())
                self.assertNotIn("HOME", values)
                self.assertFalse(any(k.startswith(("GIT_", "XDG_")) for k in values))
                runner.export("chain", {})
                self.assertIn("NESPV_ROOT=" + str(tmp / "nesp-verify"), (tmp / "env").read_text())
                self.assertEqual(values["FOUNDRY_SOLC"], str(runner.BUILD))
                jars = list(tmp.glob(".cursor/skills/*/tools/tlc.jar"))
                self.assertEqual(len(jars), 3)
                jars[0].write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "TLC"):
                    runner.export("build", {})

    def test_workflow_routes_and_preflight(self):
        routes = {
            "ci.yml": {"test": "build", "onchain-local": "chain"},
            "formal.yml": {"prove": "formal", "summary": "summary"},
            "testnet-rehearsal.yml": {"rehearse": "chain"},
            "testnet.yml": {"gate": "state", "deploy": "sign", "run": "sign", "audit-public": "testnet"},
            "testnet-report.yml": {"report": "state"},
        }
        self.assertEqual({p.name for p in WORKFLOWS.glob("*.y*ml")}, set(routes) | {"TEST-launch29.yml"})
        release = (WORKFLOWS / "TEST-launch29.yml").read_text()
        self.assertIn("\non:\n  workflow_dispatch:", release)
        self.assertNotRegex(release, r"pull_request|^  push:|^  schedule:|workflow_run:")
        self.assertEqual(release.count("environment: base-sepolia"), 2)
        self.assertLess(release.index("TESTPreRelease.py"),release.index("  deploy:"))
        self.assertIn("  deploy:\n    needs: check", release)
        self.assertIn("  journey:\n    needs: check", release)
        self.assertIn("name: TEST-29-pre-release", release)
        self.assertIn("TESTFinal.py", release)
        jobs = re.split(r"^  ([a-z-]+):\s*\n", release.split("\njobs:\n")[1], flags=re.M)
        self.assertEqual(jobs[1::2], ["check","deploy","journey","audit"])
        for job, text in zip(jobs[1::2], jobs[2::2]):
            label = "nesp-test29-${{ github.run_id }}-${{ github.run_attempt }}-" + job
            self.assertEqual(re.findall(r"^    runs-on: (.*)$", text, re.M),
                             ['[self-hosted, linux, ARM64, "' + label + '"]'])
            self.assertIn("github.ref == 'refs/heads/main'", text)
            signed = job in ("deploy", "journey")
            for key in ("environment: base-sepolia", "secrets.NESP_TESTNET_MNEMONIC", "contents: write"):
                self.assertEqual(key in text, signed)
        for filename, expected in routes.items():
            text = (WORKFLOWS / filename).read_text()
            testnet = filename in ("testnet.yml", "testnet-report.yml")
            label = "nesp-testnet" if testnet else "nesp-ci"
            blocks = re.split(r"^  ([a-z-]+):\s*\n", text.split("\njobs:\n")[1], flags=re.M)
            jobs = dict(zip(blocks[1::2], blocks[2::2]))
            if filename == "testnet.yml":
                for name in ("report", "report-deploy"):
                    self.assertIn("uses: ./.github/workflows/testnet-report.yml", jobs.pop(name))
            self.assertEqual(set(jobs), set(expected))
            for job, body in jobs.items():
                if not testnet:
                    suffix = job + ("-${{ matrix.contract }}" if job == "prove" else "")
                    label = '"nesp-ci29-${{ github.run_id }}-${{ github.run_attempt }}-' + suffix + '"'
                self.assertEqual(re.findall(r"^    runs-on: (.*)$", body, re.M),
                                 [f"[self-hosted, linux, ARM64, {label}]"], job)
                if not testnet:
                    condition = f"always() && ({PR_GUARD})" if job == "summary" else PR_GUARD
                    self.assertIn("    if: " + condition + "\n", body)
                mode = expected[job]
                prefix = ".runner-adapter/" if mode == "sign" else ""
                command = EXEC + prefix + "TESTS/onchain/ci/runner.py " + mode + " --actions"
                self.assertIn(command, body)
                if mode == "sign":
                    self.assertIn("environment: base-sepolia", body)
                    self.assertIn("ref: ${{ needs.gate.outputs.code_ref }}", body)
                    self.assertIn("NESP_SELECTED_SOURCE: ${{ needs.gate.outputs.code_ref }}", body)
                    self.assertIn("ref: ${{ github.sha }}", body)
                    self.assertLess(body.index(command), body.index("uses: ./.runner-adapter/.github/actions/testnet-sign"))
                else:
                    self.assertNotIn("environment: base-sepolia", body)
                    self.assertNotIn("secrets.NESP_TESTNET_MNEMONIC", body)
            self.assertNotRegex(text, r"pip install|foundry-toolchain@|curl -|git config --global|pull_request_target:")
        composite = (REPO / ".github/actions/testnet-sign/action.yml").read_text()
        self.assertNotIn("foundry-toolchain@", composite)
        self.assertIn("bash TESTS/onchain/ci/trusted_commit.sh", composite)
        self.assertIn("bash TESTS/onchain/ci/sign_job.sh", composite)


if __name__ == "__main__":
    unittest.main()
