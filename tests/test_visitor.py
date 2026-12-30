import pytest
import sys
from pathlib import Path
import os

TESTS_DIR = Path(__file__).parent
sys.path.insert(0, str(TESTS_DIR.parent))
from vistopia.visitor import Visitor


@pytest.fixture
def visitor():
    return Visitor(token="")


def test_get_catalog(visitor):
    catalog = visitor.get_catalog(id=11)
    assert catalog
    assert catalog.author == "梁文道"
    assert catalog.title == "八分"

    assert isinstance(catalog.catalog, list)


def test_get_content_show(visitor):
    content_show = visitor.get_content_show(id=11)
    assert content_show.author == "梁文道"
    assert content_show.title == "八分"


def test_save_show(visitor, tmpdir):

    cwd = os.getcwd()
    os.chdir(tmpdir)
    visitor.save_show(id=11, episodes={1})
    os.chdir(cwd)

    expected_file = (
        Path(tmpdir) /
        "八分" /
        "【推荐语】窦文涛：我保证《八分》会给咱们“十分”的收获.mp3"
    )

    assert expected_file.exists()
    assert os.path.getsize(expected_file) > 0


def test_save_transcript(visitor, tmpdir):

    cwd = os.getcwd()
    os.chdir(tmpdir)
    visitor.save_transcript(id=11, episodes={1})
    os.chdir(cwd)

    expected_file = (
        Path(tmpdir) /
        "八分" /
        "【推荐语】窦文涛：我保证《八分》会给咱们“十分”的收获.html"
    )

    assert expected_file.exists()
    assert os.path.getsize(expected_file) > 0

    with open(expected_file, "r", encoding="utf8") as fp:
        line = fp.readline()
        assert line.strip() == "<!DOCTYPE html>"


@pytest.mark.parametrize("keyword, expected", [
    ("八分", (11, "梁文道", "八分", "知识只求八分饱", "content")),
    ("李如一", (19, "李如一", "20世纪十大唱片里程碑", "作为乐器的录音室", "content")),
])
def test_search(visitor: Visitor, keyword: str, expected: tuple):

    data = visitor.search(keyword)
    assert isinstance(data, list)
    for k in ("id", "author", "title", "share_desc", "data_type"):
        assert all([hasattr(item, k) for item in data])
    assert any([
        (
            int(item.id),
            item.author,
            item.title,
            item.share_desc,
            item.data_type,
        ) == expected for item in data
    ])


def test_save_transcript_uses_utf8_encoding(visitor, tmp_path, monkeypatch):
    import builtins
    from types import SimpleNamespace

    html_content = (
        '<!DOCTYPE html><html><head>'
        '<link rel="stylesheet" href="/assets/article/course.css">'
        '</head><body>中文文稿内容 • ★ U0001f680</body></html>'
    )

    fake_article = SimpleNamespace(
        sort_number="1",
        title="第一讲",
        content_url="https://example.com/article.html",
    )
    fake_catalog = SimpleNamespace(
        title="测试节目",
        catalog=[SimpleNamespace(part=[fake_article])],
    )

    def fake_urlretrieve(url, filename):
        Path(filename).write_bytes(html_content.encode("utf-8"))
        return str(filename), None

    real_open = builtins.open

    def gbk_default_open(file, mode="r", *args, **kwargs):
        if "b" not in mode and "encoding" not in kwargs:
            kwargs["encoding"] = "gbk"
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(visitor, "get_catalog", lambda id: fake_catalog)
    monkeypatch.setattr("vistopia.visitor.urlretrieve", fake_urlretrieve)
    monkeypatch.setattr(builtins, "open", gbk_default_open)

    visitor.save_transcript(id=1, episodes={1})

    saved = tmp_path / "测试节目" / "第一讲.html"
    assert saved.exists()
    text = saved.read_text(encoding="utf-8")
    assert "https://api.vistopia.com.cn/assets/article/course.css" in text
    assert "中文文稿内容 • ★ U0001f680" in text
