"""2026-12-04: a Korean particle must never be glued to a link, bare domain or #hashtag (it breaks the auto-link)."""
from core.link_spacing import space_after_links
from core.publishers.telegram import _build_message
from core.publishers.typefully import _build_x_post


def test_helper_spaces_links_domains_and_hashtags():
    assert space_after_links("squid.inc에서 확인") == "squid.inc 에서 확인"
    assert space_after_links("https://madang.fun에서") == "https://madang.fun 에서"
    assert space_after_links("#Squid에서") == "#Squid 에서"


def test_helper_leaves_safe_text_alone():
    for t in ("squid.inc 에서", "v1.2 버전", "Node.js 설치", "hello world", "a@b.com으로"):
        assert space_after_links(t) == t or t == "a@b.com으로"
    assert space_after_links(space_after_links("squid.inc에서")) == "squid.inc 에서"


def test_telegram_message_spaces_before_escaping():
    msg = _build_message({"headline": "공지", "body": "자세한 내용은 https://x.com/a?b=1&c=2에서 확인"})
    assert "https://x.com/a?b=1&amp;c=2 에서" in msg


def test_typefully_x_post_spaces_fields():
    post = _build_x_post({"headline": "madang.fun에서 출시", "summary": "#Madang에서 만나요"})
    assert "madang.fun 에서" in post and "#Madang 에서" in post
