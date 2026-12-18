import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/purge-comments/skills/purge-comments/scripts"))

import verify_comments  # noqa: E402

CODE_CASES = [
    ("a.php", "<?php\n// why\n$x = 'a // b'; // c\n", "<?php\n$x = 'a // b';\n", "identical"),
    ("a.php", "<?php\n// c\n$x = 1;\n", "<?php\n$x = 2;\n", "rejected"),
    ("a.php", "<?php\n$x = 'a // b';\n", "<?php\n$x = 'a ';\n", "rejected"),
    ("a.py", "def f():\n    \"\"\"doc\"\"\"\n    return 1\n", "def f():\n    return 1\n", "identical"),
    ("a.py", "def f():\n    \"\"\"doc\"\"\"\n", "def f():\n", "rejected"),
    ("a.py", "if a:\n    b()\n    c()  # x\n", "if a:\n    b()\nc()\n", "rejected"),
    ("a.py", 'f(\n    """text"""\n)\n', "f(\n)\n", "rejected"),
    ("a.yaml", "a:\n  b: 1 # c\n", "a:\n  b: 1\n", "identical"),
    ("a.yaml", "a:\n  b: 1 # c\n", "a:\nb: 1\n", "rejected"),
    ("a.sh", "#!/bin/bash\n# c\nls\n", "ls\n", "rejected"),
    ("a.c", "int/**/x;\n", "intx;\n", "rejected"),
    ("a.ts", "f(/* c */ x);\n", "f(x);\n", "identical"),
    ("a.ts", "// c\r\nf();\r\n", "f();\n", "rejected"),
    ("a.tsx", "const a = 1; // c\n", "const a = 1;\n", "unproven"),
    ("a.tsx", "const a = 1; // c\n", "const a = 2;\n", "rejected"),
    ("a.js", "const A = () => <p>see https://x.io ok</p>;\n", "const A = () => <p>see https:\n", "unproven"),
    ("a.js", "f(); // c\n", "f();\n", "identical"),
    ("a.unknownext", "x # c\n", "x\n", "unproven"),
]

ANNOTATION_CASES = [
    ("a.go", "//go:build linux\npackage a\n", "package a\n", "rejected"),
    ("a.ts", "// @ts-ignore\nf();\n", "f();\n", "rejected"),
    ("a.tsx", "// @ts-ignore\nf();\n", "f();\n", "rejected"),
    ("a.ts", "// eslint-disable-next-line no-eval -- legacy\nf();\n",
             "// eslint-disable-next-line no-eval\nf();\n", "identical"),
    ("a.ts", "// eslint-disable-next-line no-eval, no-alert\nf();\n",
             "// eslint-disable-next-line no-eval\nf();\n", "rejected"),
    ("a.py", "x = 1  # noqa: E501\n", "x = 1\n", "rejected"),
    ("a.py", "x = 1  # type: ignore[arg-type]\n", "x = 1  # type: ignore\n", "rejected"),
    ("a.sql", "select /*+ INDEX(t i) */ 1;\n", "select 1;\n", "rejected"),
    ("a.php", "<?php\n/**\n * Loads.\n * @param list<int> $ids The ids to load\n */\nfunction f($ids) {}\n",
              "<?php\n/**\n * @param list<int> $ids\n */\nfunction f($ids) {}\n", "identical"),
    ("a.php", "<?php\n/** @param list<int> $ids */\nfunction f($ids) {}\n",
              "<?php\n/** @param $ids */\nfunction f($ids) {}\n", "rejected"),
    ("a.php", "<?php\n/** @param $id The id */\nfunction f($id) {}\n",
              "<?php\nfunction f($id) {}\n", "identical"),
    ("a.php", "<?php\n/** @return array{a: int, b: string} The row */\nfunction f() {}\n",
              "<?php\n/** @return array{a: int, b: string} */\nfunction f() {}\n", "identical"),
    ("a.php", "<?php\n/** @return array{a: int, b: string} */\nfunction f() {}\n",
              "<?php\n/** @return array{a: int} */\nfunction f() {}\n", "rejected"),
    ("a.php", "<?php\n/** @ORM\\Column(type=\"string\") */\n$x = 1;\n", "<?php\n$x = 1;\n", "rejected"),
    ("a.php", "<?php\n/** @author Me */\n$x = 1;\n", "<?php\n$x = 1;\n", "identical"),
    ("a.js", "/** @type {Map<string, {a: number}>} cache */\nlet c;\n",
             "/** @type {Map<string, {a: number}>} */\nlet c;\n", "identical"),
    ("a.js", "/** @type {Map<string, number>} */\nlet c;\n", "let c;\n", "rejected"),
    ("a.js", "/** @param id The id */\nfunction f(id) {}\n", "function f(id) {}\n", "identical"),
    ("a.py", "def f():\n    \"\"\"\n    >>> f()\n    1\n    \"\"\"\n    return 1\n",
             "def f():\n    return 1\n", "rejected"),
    ("a.py", "# see the format: ruff is strict\nx = 1\n", "x = 1\n", "identical"),
]

EXTRACTED = [
    ("a.php", "/** @method int foo(string $a) Adds. */", ["@method int foo(string $a)"]),
    ("a.php", "/** @method static Foo make(callable(int): string $f) Adds (one) */",
              ["@method static Foo make(callable(int): string $f)"]),
    ("a.js", '/* webpackChunkName: "a", webpackPrefetch: true */', ['webpackChunkName: "a"', "webpackPrefetch: true"]),
    ("a.php", "/** @template T of Foo The item */", ["@template T of Foo"]),
    ("a.php", "/**\n * @param int | string $id The id\n * @throws Foo When it fails\n */",
              ["@param int | string $id", "@throws Foo"]),
    ("a.php", "/** @param callable(int): string $f The mapper */", ["@param callable(int): string $f"]),
    ("a.php", "/** @var int The value of $x */", ["@var int"]),
    ("a.php", "/** @return $this */", ["@return $this"]),
    ("a.php", "/**\n * @return array{\n *   a: int,\n * } The row\n */", ["@return array{ a: int, }"]),
    ("a.php", "/** @phpstan-param list<int> $x The ids */", ["@phpstan-param list<int> $x"]),
    ("a.php", "/** @psalm-suppress MixedArgument */", ["@psalm-suppress MixedArgument"]),
    ("a.php", "// @phpstan-ignore argument.type (legacy)", ["@phpstan-ignore argument.type"]),
    ("a.php", "/** @deprecated Use Bar instead */", ["@deprecated"]),
    ("a.js", "/** @param {string} [id] - The id */", ["@param {string} [id]"]),
    ("a.js", "/* webpackChunkName: \"my chunk\" */", ['webpackChunkName: "my chunk"']),
    ("a.java", "/** @param id The id */", []),
    ("a.sh", "# shellcheck disable=SC2086", ["shellcheck disable=SC2086"]),
]

JSX_CASES = [
    ("a.tsx", "<p>\n  {/* c */}\n  a\n</p>;\n", "<p>\n  a\n</p>;\n", "unproven"),
    ("a.tsx", "<p>\n  {/*\n    c\n  */}\n  a\n</p>;\n", "<p>\n  a\n</p>;\n", "unproven"),
    ("a.tsx", "<p>\n  {/* c */} a\n</p>;\n", "<p>\n  a\n</p>;\n", "unproven"),
    ("a.tsx", "try { f(); } catch {/* c */}\n<p>{/* d */}</p>;\n", "try { f(); } catch {}\n<p></p>;\n", "unproven"),
    ("a.js", "<p>{/* c */}</p>;\n", "<p></p>;\n", "unproven"),
    ("a.tsx", "f({});\n", "f();\n", "rejected"),
    ("a.tsx", "<p>\n  {/* c */}\n  {a}\n</p>;\n", "<p>\n</p>;\n", "rejected"),
    ("a.ts", "try { f(); } catch {/* c */}\n", "try { f(); } catch\n", "rejected"),
]

PHP_LIST = "<ul>\n<?php foreach ($a as $b): // each ?>\n<li>x</li>\n<?php endforeach; ?>\n</ul>\n"
TEMPLATE_CASES = [
    ("a.php", PHP_LIST, PHP_LIST.replace(" // each ?>", ""), "unproven"),
    ("a.php", "<?php // c ?><b>x</b>\n", "<?php\n", "unproven"),
    ("a.php", "<?php f(); ?>\n<!-- c -->\n<b>x</b>\n", "<?php f(); ?>\n<b>x</b>\n", "identical"),
    ("a.blade.php", "<b>x</b>\n{{-- c --}}\n<b>y</b>\n", "<b>x</b>\n<b>y</b>\n", "unproven"),
    ("a.scss", "a {\n  b: c; // e\n}\n", "a {\n  b: c;\n}\n", "unproven"),
    ("Dockerfile", "FROM a\nRUN b && \\\n  # c\n  d\n", "FROM a\nRUN b && \\\n  d\n", "unproven"),
]
SPACE_CASES = [
    ("a.sh", "rm $DIR /tmp # c\n", "rm $DIR/tmp\n", "rejected"),
    ("a.sh", "[ $a ] # c\n", "[$a]\n", "rejected"),
    ("a.css", ".card /* the title */ .title{}\n", ".card.title{}\n", "rejected"),
    ("a.css", ".card /* the title */ .title{}\n", ".card .title{}\n", "identical"),
    ("a.c", "x = a - -b; // c\n", "x = a --b;\n", "rejected"),
    ("a.html.twig", "{{ a }} {{ b }}{# c #}\n", "{{ a }}{{ b }}\n", "rejected"),
    ("a.ts", "f(a /* c */, b);\n", "f(a, b);\n", "identical"),
]
PEP_723 = "# /// script\n# dependencies = [\"rich\"]\n# ///\nimport rich\n"
CGO = "package a\n\n/*\nint f() { return 1; }\n*/\nimport \"C\"\n"
TOOL_CASES = [
    ("a.py", PEP_723, "import rich\n", "rejected"),
    ("a.py", PEP_723, PEP_723.replace("# dependencies = [\"rich\"]\n", ""), "rejected"),
    ("a.go", CGO, "package a\n\nimport \"C\"\n", "rejected"),
    ("a.go", "func ExampleF() {\n\tf()\n\t// Output:\n\t// 1\n}\n", "func ExampleF() {\n\tf()\n\t// Output:\n}\n", "rejected"),
    ("a.go", "// Code generated by x. DO NOT EDIT.\npackage a\n", "package a\n", "rejected"),
    ("a.sql", "-- +goose Up\nselect 1;\n", "select 1;\n", "rejected"),
    ("a.sql", "-- migrate:up\nselect 1;\n", "select 1;\n", "rejected"),
    ("a.sql", "-- name: GetUser :one\nselect 1;\n", "select 1;\n", "rejected"),
    ("a.py", "f(x)  # nosec\n", "f(x)\n", "rejected"),
    ("a.php", "<?php\n/** @runInSeparateProcess */\nfunction f() {}\n", "<?php\nfunction f() {}\n", "rejected"),
    ("a.php", "<?php\n/** @use T<int> */\nuse T;\n", "<?php\nuse T;\n", "rejected"),
    ("a.php", "<?php\n/* @var Foo $a */\n$a->b();\n", "<?php\n$a->b();\n", "rejected"),
    ("a.php", "<?php\n/** @var $a Foo */\n$a->b();\n", "<?php\n$a->b();\n", "rejected"),
    ("a.js", "/** @jest-environment jsdom */\nf();\n", "f();\n", "rejected"),
    ("a.js", "/* global foo */\nfoo();\n", "foo();\n", "rejected"),
    ("a.ts", "// deno-lint-ignore no-explicit-any\nf();\n", "f();\n", "rejected"),
    ("a.c", "switch (a) {\ncase 1: f(); /* fall through */\ncase 2: g();\n}\n", "switch (a) {\ncase 1: f();\ncase 2: g();\n}\n", "rejected"),
    ("a.yaml", "#cloud-config\na: 1\n", "a: 1\n", "rejected"),
    ("a.yaml", "- uses: a/b@abc # v4.1.0\n", "- uses: a/b@abc\n", "rejected"),
    ("a.sh", "#SBATCH --time=1\nls\n", "ls\n", "rejected"),
    ("a.html", "<!--[if IE]><b>x</b><![endif]-->\n<b>y</b>\n", "<b>y</b>\n", "rejected"),
    ("a.ts", "// newtool:disable\nf();\n", "f();\n", "unproven"),
    ("a.ts", "/** @newtool strict */\nf();\n", "f();\n", "unproven"),
    ("a.ts", "// see https://x.io for more\nf();\n", "f();\n", "identical"),
    ("a.cs", "/// <summary>x</summary>\nint a;\n", "int a;\n", "identical"),
    ("a.ts", "/// <reference types=\"node\" />\nf();\n", "f();\n", "rejected"),
    ("a.php", "<?php\n// @phpstan-ignore-next-line the lib is wrong\nf();\n", "<?php\n// @phpstan-ignore-next-line\nf();\n", "identical"),
    ("a.php", "<?php\n/** @return the id */\nfunction f() {}\n", "<?php\nfunction f() {}\n", "identical"),
    ("a.py", "x = 1  # pylint: disable=a  # why\n", "x = 1  # pylint: disable=a\n", "identical"),
    ("a.py", "# We removed the noqa here\nx = 1\n", "x = 1\n", "identical"),
    ("a.py", "x = 1  # why  # noqa: E501\n", "x = 1\n", "rejected"),
    ("a.ts", "// Tell prettier-ignore to skip\nf();\n", "f();\n", "identical"),
]

def php(doc, code):
    return "<?php\n" + (f"/** {doc} */\n" if doc else "") + code + "\n"


SIGNATURE = "#[A(x: [1], y: ')')]\npublic static function f(#[\\SensitiveParameter] ?string $a, int|Foo $b = 1, string ...$c): ?Bar {}"
CONSTRUCTOR = "public function __construct(private readonly ?string $kid, private array $members = []) {}"
NATIVE_TYPE_CASES = [
    ("@return Bar|null the bar", SIGNATURE, "identical"),
    ("@param string|null $a the a", SIGNATURE, "identical"),
    ("@param Foo|int $b the b", SIGNATURE, "identical"),
    ("@param string ...$c the c", SIGNATURE, "identical"),
    ("@param string|null $kid the kid", CONSTRUCTOR, "identical"),
    ("@var string the name", "private const string NAME = 'a';", "identical"),
    ("@var ?int the size", "private static ?int $size = null;", "identical"),
    ("@return Bar the bar", SIGNATURE, "rejected"),
    ("@param non-empty-string $a the a", SIGNATURE, "rejected"),
    ("@param string|null $z the z", SIGNATURE, "rejected"),
    ("@param array<string, int> $members the members", CONSTRUCTOR, "rejected"),
    ("@param int $a the a", "function f($a) {}", "rejected"),
    ("@return int the a", "function f() {}", "rejected"),
    ("@var list<int>", "private array $a;", "rejected"),
    ("@var Foo $x", "$x = g();", "rejected"),
    ("@throws Foo", SIGNATURE, "rejected"),
]


class VerifyTest(unittest.TestCase):
    def check(self, cases):
        for name, before, after, expected in cases:
            with self.subTest(name=name, before=before, after=after):
                verdict, reason = verify_comments.verify(name, before.encode(), after.encode())
                self.assertEqual(expected, verdict, reason)
                self.assertEqual(expected == "identical", reason == "")

    def test_compares_the_code_without_its_comments(self):
        self.check(CODE_CASES)

    def test_handles_the_files_that_mix_languages(self):
        self.check(TEMPLATE_CASES)

    def test_rejects_a_lost_space_that_carries_a_meaning(self):
        self.check(SPACE_CASES)

    def test_protects_the_comments_of_many_tools(self):
        self.check(TOOL_CASES)

    def test_accepts_the_removal_of_a_whole_jsx_comment(self):
        self.check(JSX_CASES)

    def test_protects_the_annotations_that_tools_read(self):
        self.check(ANNOTATION_CASES)

    def test_extracts_the_annotation_without_its_prose(self):
        for name, comment, expected in EXTRACTED:
            with self.subTest(comment=comment):
                self.assertEqual(expected, verify_comments.annotations(name, comment))

    def test_accepts_the_removal_of_a_tag_that_repeats_the_native_type(self):
        self.check([("a.php", php(doc, code), php("", code), expected) for doc, code, expected in NATIVE_TYPE_CASES])

    def test_protects_a_tag_whose_native_type_belongs_to_another_function(self):
        before = php("@return int", "function f(): int {}") + "/** @return int */\nfunction g() {}\n"
        self.check([("a.php", before, "<?php\nfunction f(): int {}\nfunction g() {}\n", "rejected")])

    def test_names_the_lost_annotation(self):
        _, reason = verify_comments.verify("a.py", b"x = 1  # noqa: E501\n", b"x = 1\n")
        self.assertEqual("annotation lost: noqa: E501", reason)

    def test_non_utf8_is_unproven(self):
        self.assertEqual("unproven", verify_comments.verify("a.php", b"<?php // \xe9\n", b"<?php\n")[0])

    def test_names_the_first_line_that_differs(self):
        _, reason = verify_comments.verify("a.php", b"<?php\n// c\n$x = 1;\n", b"<?php\n$x = 2;\n")
        self.assertIn("line 3", reason)


class CliTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.before, self.after = Path(directory.name, "before"), Path(directory.name, "after")
        self.before.mkdir()
        self.after.mkdir()
        self.add("same file.py", "x = 1  # c\n", "x = 1\n")
        self.add("view.tsx", "f(); // c\n", "f();\n")
        self.add("changed.py", "x = 1\n", "x = 2\n")
        self.add("missing.py", "x = 1\n", None)

    def add(self, name, before, after):
        (self.before / name).write_text(before)
        if after is not None:
            (self.after / name).write_text(after)

    def run_without_output(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return verify_comments.main([str(argument) for argument in arguments])

    def run_cli(self, *names):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = verify_comments.main([str(self.before), str(self.after), *names])
        return code, [line.split("\t") for line in output.getvalue().splitlines()]

    def test_prints_one_line_per_file_and_fails_on_a_rejection(self):
        code, lines = self.run_cli("same file.py", "view.tsx", "changed.py", "missing.py")
        self.assertEqual(1, code)
        self.assertEqual(
            [["identical", "same file.py"], ["unproven", "view.tsx"], ["rejected", "changed.py"], ["rejected", "missing.py"]],
            [line[:2] for line in lines],
        )

    def test_exit_code_tells_whether_everything_is_proven(self):
        self.assertEqual(0, self.run_cli("same file.py")[0])
        self.assertEqual(3, self.run_cli("same file.py", "view.tsx")[0])

    def test_a_file_that_breaks_the_parser_does_not_stop_the_others(self):
        code = "x = " + "1+" * 20000 + "1\n"
        self.add("deep.py", code, code)
        code, lines = self.run_cli("deep.py", "same file.py")
        self.assertEqual(3, code)
        self.assertEqual([["unproven", "deep.py"], ["identical", "same file.py"]], [line[:2] for line in lines])

    def test_refuses_to_compare_a_directory_with_itself(self):
        for before in ("", self.after):
            with self.subTest(before=before), self.assertRaises(SystemExit) as error:
                self.run_without_output(before, self.after if before else ".", "same file.py")
            self.assertEqual(2, error.exception.code)

    def test_reads_the_paths_from_a_null_separated_file(self):
        paths = self.before / "paths"
        paths.write_bytes("same file.py\0changed.py\0".encode())
        code, lines = self.run_cli("--files-from", str(paths))
        self.assertEqual(1, code)
        self.assertEqual(["same file.py", "changed.py"], [line[1] for line in lines])


if __name__ == "__main__":
    unittest.main()
