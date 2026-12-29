from starlette.staticfiles import StaticFiles


def make_site(root):
    (root / "static").mkdir()
    (root / "static" / "app.css").write_text("ok")
    (root / "static" / "img").mkdir()
    (root / "static" / "img" / "logo.svg").write_text("ok")
    (root / "static_private").mkdir()
    (root / "static_private" / "keys.txt").write_text("private")
    (root / "static.bak").write_text("private")
    (root / "staticfiles.db").write_text("private")
    (root / "other").mkdir()
    (root / "other" / "notes.txt").write_text("private")
    return root


def found(root, path, **kwargs):
    """Whether StaticFiles would serve path."""
    app = StaticFiles(directory=str(root / "static"), **kwargs)
    try:
        return app.lookup_path(path)[1] is not None
    except Exception:
        return False
