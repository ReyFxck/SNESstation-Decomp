#!/usr/bin/env python3
"""Self-tests for the isolated historical EE stage-one bootstrap."""
from __future__ import annotations

import io
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from pathlib import Path

from bootstrap_ee_gcc_stage1 import (
    AARCH64_CONFIG_PATCH,
    AARCH64_GCC_HOST_PATCH,
    ARCHIVES,
    Archive,
    RECIPE_DIR,
    download_archive,
    verify_archived_recipe,
    BuildFailure,
    C_O_PROBE_PATCH,
    CXX_MODERN_HOST_PATCH,
    HOST_CFLAGS,
    apply_patch_once,
    patchset_signature,
    poisoned_c_o_cache,
    preserve_poisoned_gcc_build,
    safe_archive_path,
    safe_extract_archive,
)


class StageOneBootstrapTest(unittest.TestCase):
    def test_host_dialect_prevents_gcc15_c23_prototype_errors(self) -> None:
        self.assertIn("-std=gnu89", HOST_CFLAGS.split())
        from bootstrap_ee_gcc_stage1 import clean_host_environment
        environment = clean_host_environment()
        self.assertIn("-std=gnu89", environment["CFLAGS"].split())
        self.assertNotIn("-std=gnu89", environment["CXXFLAGS"].split())

    @unittest.skipUnless(shutil.which("gcc"), "host GCC is unavailable")
    def test_legacy_getcwd_declaration_compiles_with_host_flags(self) -> None:
        import shlex
        source = "#include <unistd.h>\nchar *getcwd ();\nint main(void) { char b[128]; return getcwd(b, sizeof b) == 0; }\n"
        result = subprocess.run(["gcc", *shlex.split(HOST_CFLAGS), "-x", "c",
                                 "-fsyntax-only", "-"], input=source, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_host_flags_accept_gcc14_legacy_configure_probes(self) -> None:
        # GCC 14 promotes these three pre-C99 diagnostics to errors by default.
        # Binutils 2.14's generated configure probes intentionally use that
        # historical source form, so downgrade only those diagnostics.
        for diagnostic in (
            "implicit-int",
            "implicit-function-declaration",
            "incompatible-pointer-types",
        ):
            self.assertIn(f"-Wno-error={diagnostic}", HOST_CFLAGS)

    def test_archive_contract_is_fully_pinned(self) -> None:
        self.assertEqual(
            [archive.name for archive in ARCHIVES],
            ["binutils-2.14.tar.gz", "gcc-3.2.2.tar.gz"],
        )
        for archive in ARCHIVES:
            self.assertTrue(archive.url.startswith("https://ftp.gnu.org/"))
            self.assertEqual(len(archive.sha256), 64)

    def test_archived_recipe_is_pinned_and_available_without_git(self) -> None:
        verify_archived_recipe(RECIPE_DIR)
        with tempfile.TemporaryDirectory() as name:
            with self.assertRaises(BuildFailure):
                verify_archived_recipe(Path(name))

    def test_download_uses_verified_mirror_after_failure_and_corruption(self) -> None:
        payload = b"pinned release bytes"
        archive = Archive("test.tar.gz", "https://ftp.gnu.org/gnu/test/test.tar.gz",
                          hashlib.sha256(payload).hexdigest(), "test", "test.patch")
        class Response(io.BytesIO):
            headers = {}
            status = 200
            def getcode(self):
                return self.status
        with tempfile.TemporaryDirectory() as name, patch(
                "bootstrap_ee_gcc_stage1.urllib.request.urlopen",
                side_effect=[OSError("network unavailable"), Response(b"corrupt"), Response(payload)]) as opener:
            result = download_archive(archive, Path(name))
            self.assertEqual(result.read_bytes(), payload)
            self.assertEqual(opener.call_count, 3)
            self.assertIn("mirrors.kernel.org", opener.call_args.args[0].full_url)

    def test_archive_paths_must_stay_under_expected_root(self) -> None:
        self.assertEqual(
            safe_archive_path("gcc-3.2.2/gcc/tree.c", "gcc-3.2.2"),
            ("gcc-3.2.2", "gcc", "tree.c"),
        )
        with self.assertRaises(BuildFailure):
            safe_archive_path("../escape", "gcc-3.2.2")
        with self.assertRaises(BuildFailure):
            safe_archive_path("other/file", "gcc-3.2.2")

    def test_safe_extractor_accepts_regular_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            root = Path(name)
            archive = root / "source.tar.gz"
            payload = b"historical source\n"
            with tarfile.open(archive, "w:gz") as output:
                directory = tarfile.TarInfo("gcc-3.2.2")
                directory.type = tarfile.DIRTYPE
                directory.mode = 0o755
                output.addfile(directory)
                member = tarfile.TarInfo("gcc-3.2.2/README")
                member.size = len(payload)
                member.mode = 0o644
                output.addfile(member, io.BytesIO(payload))

            with redirect_stdout(io.StringIO()):
                extracted = safe_extract_archive(
                    archive, root / "source", "gcc-3.2.2"
                )

            self.assertEqual((extracted / "README").read_bytes(), payload)

    def test_safe_extractor_rejects_links(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            root = Path(name)
            archive = root / "source.tar.gz"
            with tarfile.open(archive, "w:gz") as output:
                member = tarfile.TarInfo("gcc-3.2.2/link")
                member.type = tarfile.SYMTYPE
                member.linkname = "../../escape"
                output.addfile(member)

            with self.assertRaises(BuildFailure):
                safe_extract_archive(archive, root / "source", "gcc-3.2.2")

    def test_aarch64_patch_updates_legacy_config_scripts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            root = Path(name)
            (root / "config.sub").write_text(
                """case $basic_machine in
	1750a | 580 \\
	| a29k \\
	| alpha | alphaev[4-8] | alphaev56 | alphaev6[78] | alphapca5[67] \\
	| alpha64 | alpha64ev[4-8] | alpha64ev56 | alpha64ev6[78] | alpha64pca5[67] \\
	| arc | arm | arm[bl]e | arme[lb] | armv[2345] | armv[345][lb] | avr \\
	| clipper \\
	| d10v | d30v | dlx | dsp16xx \\
	| fr30 | frv \\
*) ;;
case $basic_machine in
	| a29k-* \\
	| alpha-* | alphaev[4-8]-* | alphaev56-* | alphaev6[78]-* \\
	| alpha64-* | alpha64ev[4-8]-* | alpha64ev56-* | alpha64ev6[78]-* \\
	| alphapca5[67]-* | alpha64pca5[67]-* | arc-* \\
	| arm-*  | armbe-* | armle-* | armeb-* | armv*-* \\
	| avr-* \\
	| bs2000-* \\
*) ;;
""",
                encoding="utf-8",
            )
            (root / "config.guess").write_text(
                """case x in
    i*86:Minix:*:*)
	echo ${UNAME_MACHINE}-pc-minix
	exit 0 ;;
    arm*:Linux:*:*)
	echo ${UNAME_MACHINE}-unknown-linux-gnu
	exit 0 ;;
esac
""",
                encoding="utf-8",
            )

            with redirect_stdout(io.StringIO()):
                apply_patch_once(root, AARCH64_CONFIG_PATCH, ".stamp")

            self.assertIn("| aarch64 | arc | arm", (root / "config.sub").read_text())
            self.assertIn("aarch64:Linux:*:*)", (root / "config.guess").read_text())
            self.assertTrue((root / ".stamp").is_file())

    def test_gcc_patch_accepts_aarch64_only_as_a_build_host(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            root = Path(name)
            (root / "gcc").mkdir()
            (root / "gcc" / "config.gcc").write_text(
                """case $machine in
*local*)
	rest=`echo $machine | sed -e \"s/$cpu_type-//\"`
	if test -f $srcdir/config/$cpu_type/t-$rest
	then tmake_file=$cpu_type/t-$rest
	fi
	;;
1750a-*-*)
	# 1750a is only supported as a target.
	case \"$build,$host\" in 1750a*,* | *,1750a* )
		exit 1
	esac
	;;
esac
""",
                encoding="utf-8",
            )

            with redirect_stdout(io.StringIO()):
                apply_patch_once(root, AARCH64_GCC_HOST_PATCH, ".host-stamp")

            config = (root / "gcc" / "config.gcc").read_text()
            self.assertIn("aarch64-*-linux*)", config)
            self.assertIn("supported only as a build/host", config)
            self.assertTrue((root / ".host-stamp").is_file())

    def test_cxx_patch_restores_modern_host_lvalue_compatibility(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            root = Path(name)
            source = root / "gcc" / "cp"
            source.mkdir(parents=True)
            (source / "decl.c").write_text(
                """
/* The binding level currently in effect.  */

#define current_binding_level\t\t\t\\
  (cfun && cp_function_chain->bindings\t\t\\
   ? cp_function_chain->bindings\t\t\\
   : scope_chain->bindings)

/* The binding level of the current class, if any.  */
""",
                encoding="utf-8",
            )

            with redirect_stdout(io.StringIO()):
                apply_patch_once(root, CXX_MODERN_HOST_PATCH, ".cxx-host-stamp")

            text = (source / "decl.c").read_text(encoding="utf-8")
            self.assertIn("? &cp_function_chain->bindings", text)
            self.assertIn(": &scope_chain->bindings))", text)

    def test_c_o_probe_patch_uses_valid_iso_c(self) -> None:
        patch = C_O_PROBE_PATCH.read_text(encoding="utf-8")
        self.assertIn("int foo(void) { return 0; }", patch)
        self.assertIn("foo(){}", patch)
        self.assertEqual(64, len(patchset_signature()))

    def test_empty_output_option_cache_is_detected_and_preserved(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            work = Path(name)
            build = work / "build" / "gcc-ee-stage1"
            stamps = work / "stamps"
            build.mkdir(parents=True)
            stamps.mkdir()
            (build / "Makefile").write_text(
                "CC = gcc\nOUTPUT_OPTION =\n", encoding="utf-8"
            )
            for step in ("04-gcc-configure", "05-gcc-build", "06-gcc-install"):
                (stamps / step).write_text("old\n", encoding="utf-8")

            self.assertTrue(poisoned_c_o_cache(build))
            with redirect_stdout(io.StringIO()):
                saved = preserve_poisoned_gcc_build(work, build, stamps)

            self.assertIsNotNone(saved)
            self.assertTrue((saved / "Makefile").is_file())
            self.assertTrue(build.is_dir())
            self.assertFalse(any((stamps / step).exists() for step in (
                "04-gcc-configure", "05-gcc-build", "06-gcc-install"
            )))

    def test_valid_output_option_cache_is_retained(self) -> None:
        with tempfile.TemporaryDirectory(prefix="snesstation-bootstrap-test-") as name:
            work = Path(name)
            build = work / "build" / "gcc-ee-stage1"
            build.mkdir(parents=True)
            (build / "Makefile").write_text(
                "OUTPUT_OPTION = -o $@\n", encoding="utf-8"
            )
            self.assertFalse(poisoned_c_o_cache(build))
            self.assertIsNone(
                preserve_poisoned_gcc_build(work, build, work / "stamps")
            )


if __name__ == "__main__":
    unittest.main()
