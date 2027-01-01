import os
import shutil
import tempfile

from git import Repo
from fs.opener import parse
from nose.tools import eq_
from gitfs2.opener import GitFSOpener

try:
    from mock import patch
except ImportError:
    from unittest.mock import patch


@patch.dict(GitFSOpener.update_registry, clear=True)
def test_switch_cached_branch():
    root = tempfile.mkdtemp()
    try:
        source = os.path.join(root, "source")
        repo = Repo.init(source)
        for branch in ("first", "second"):
            repo.git.checkout("-b", branch)
            with open(os.path.join(source, "value"), "w") as stream:
                stream.write(branch)
            repo.index.add(["value"])
            repo.index.commit(branch)

        opener = GitFSOpener()
        cache = os.path.join(root, "cache")
        with patch("gitfs2.repo.get_app_home", return_value=cache):
            for branch in ("first", "second", "first"):
                url = "file://%s?branch=%s" % (source, branch)
                parsed = parse(url)
                with opener.open_fs(url, parsed, False, False, root) as tree:
                    eq_(tree.readtext("value"), branch)
            # Opening the same branch again should not touch Git.
            with patch("git.Repo", side_effect=AssertionError):
                with opener.open_fs(url, parsed, False, False, root) as tree:
                    eq_(tree.readtext("value"), "first")
    finally:
        shutil.rmtree(root)
