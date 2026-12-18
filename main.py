"""Copy the bundled entry.png to /output/entry.png (stdlib only, no network).

The copy is validated and atomic: the source must be a non-empty PNG of at
most 1 MiB, it is first written to a temporary file in the output
directory, and only then moved into place with os.replace(). A crash or a
bad source therefore never leaves a truncated /output/entry.png behind,
and the result is always byte-identical to the bundled entry.png.
"""
import os
import shutil
import tempfile

MAX_BYTES = 1024 * 1024  # 1 MiB, matching the bounty size limit
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_source(src):
    """Return the source size, raising ValueError if it is not usable."""
    size = os.path.getsize(src)
    if size == 0:
        raise ValueError("entry.png is empty")
    if size > MAX_BYTES:
        raise ValueError(f"entry.png is {size} bytes, over the 1 MiB limit")
    with open(src, "rb") as handle:
        if handle.read(len(PNG_SIGNATURE)) != PNG_SIGNATURE:
            raise ValueError("entry.png does not start with a PNG signature")
    return size


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    expected_size = validate_source(src)

    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")

    # Write beside the destination so os.replace() stays on one filesystem
    # and is atomic; clean the temporary file up if anything fails.
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as tmp_file, open(src, "rb") as src_file:
            shutil.copyfileobj(src_file, tmp_file)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        if os.path.getsize(tmp_path) != expected_size:
            raise IOError("copied file size does not match entry.png")
        # mkstemp creates the file mode 0600; make the published image
        # readable like a normal output file before moving it into place.
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, dest)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


if __name__ == "__main__":
    main()
