"""Check internal Markdown links in the checkout or a tag and extracted package documents."""

import argparse
import html
import posixpath
import re
import subprocess
import tomllib
import unicodedata
from functools import cache
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from package import BLOCKS, ROOT, link_spans, markdown_prose


def anchors(text):
    """GitHub-style heading IDs, including duplicate headings and CJK text."""
    prose = BLOCKS.sub("", text)
    ids = set(re.findall(r"""<[^>]*?\b(?:name|id)=["']([^"']+)["']""", markdown_prose(text)))
    for heading in re.findall(r"^ {0,3}#{1,6}[ \t]+(.+)$", prose, re.M):
        heading = re.sub(r"[ \t]+#+[ \t]*$", "", heading)
        heading = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
        heading = html.unescape(re.sub(r"<[^>]+>", "", heading)).strip().lower()
        slug = "".join(c for c in heading if c in "-_ " or unicodedata.category(c)[0] in "LMN")
        slug = slug.replace(" ", "-")
        base = slug
        n = 0
        while slug in ids:
            n += 1
            slug = f"{base}-{n}"
        ids.add(slug)
    return ids


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode()


def repo_files(tag):
    if tag:
        ref = f"refs/tags/{tag}"
        names = git("ls-tree", "-r", "-z", "--name-only", ref).split("\0")

        def read(path):
            return git("show", f"{ref}:{path}")
    else:
        names = git("ls-files", "-z").split("\0")
        names += git("ls-files", "-z", "--others", "--exclude-standard", "--", "docs").split("\0")

        def read(path):
            return (ROOT / path).read_text(encoding="utf-8")

    files = {name for name in names if name and not name.startswith(("local-fixtures/", ".worktrees/"))
             and (tag or (ROOT / name).is_file())}
    files.update({str(parent) for name in files for parent in PurePosixPath(name).parents})
    return files, cache(read)


def check(label, files, read, remote=None):
    docs = sorted(path for path in files if path.lower().endswith(".md"))
    errors = []
    references = fragments = versioned = 0

    @cache
    def ids(path, reader):
        return anchors(reader(path))

    def ref(label):
        return " ".join(label.casefold().split())

    for doc in docs:
        text = read(doc)
        prose = markdown_prose(text)
        definitions = {ref(name) for name in re.findall(r"^ {0,3}\[([^\]\n]+)\]:\s+\S", prose, re.M)}
        for title, name in re.findall(r"\[([^\[\]\n]*)\]\[([^\[\]\n]*)\]", prose):
            if ref(name or title) not in definitions:
                errors.append(f"{doc}: [{title}][{name}] (undefined reference)")
        for start, end in link_spans(prose):
            raw = html.unescape(text[start:end])
            url = urlsplit(raw)
            names, reader = files, read
            if url.scheme or url.netloc:
                if not remote or not raw.startswith(remote[0]):
                    continue
                prefix = next(p for p in remote[0] if raw.startswith(p))
                names, reader = remote[1:]
                path = unquote(url.path[len(urlsplit(prefix).path):])
                versioned += 1
            else:
                path = posixpath.join(posixpath.dirname(doc), unquote(url.path)) if url.path else doc
                references += 1
            path = posixpath.normpath(path)
            fragment = unquote(url.fragment)
            line = text.count("\n", 0, start) + 1
            location = f"{doc}:{line} {raw}"
            if path not in names:
                errors.append(f"{location} (missing or wrong case)")
            elif fragment:
                fragments += 1
                if path.lower().endswith(".md"):
                    if fragment not in ids(path, reader):
                        errors.append(f"{location} (missing anchor)")
                elif lines := re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment):
                    first, last = lines.groups()
                    if not 1 <= int(first) <= int(last or first) <= len(reader(path).splitlines()):
                        errors.append(f"{location} (invalid line range)")

    print(f"{label}: documents={len(docs)} relative={references} versioned={versioned} "
          f"fragments={fragments} errors={len(errors)}")
    for error in errors:
        print(error)
    return len(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="check an existing local tag instead of the worktree")
    parser.add_argument("--package", type=Path, action="append", default=[],
                        help="extracted directory containing README.md and adjacent package files")
    args = parser.parse_args()
    files, read = repo_files(args.tag)
    package = tomllib.loads(read("Cargo.toml"))["workspace"]["package"]
    tag = args.tag or "v" + package["version"]
    repo = package["repository"]
    urls = (f"{repo}/blob/{tag}/",
            f"https://raw.githubusercontent.com/{repo.removeprefix('https://github.com/')}/{tag}/")
    errors = check(args.tag or "checkout", files, read)
    for directory in args.package:
        shipped = {p.relative_to(directory).as_posix() for folder in (directory, directory / "docs")
                   for p in folder.glob("*") if p.is_file()}
        if not {"README.md", "README_zh.md"} <= shipped:
            parser.error(f"Missing READMEs in {directory}")
        errors += check(directory.name, shipped, lambda p: (directory / p).read_text(encoding="utf-8"),
                        (urls, files, read))
    raise SystemExit(int(bool(errors)))


if __name__ == "__main__":
    main()
