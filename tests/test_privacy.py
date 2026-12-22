from ghe_activity import privacy
from ghe_activity.config import Config

from .fakes import SETTINGS


def test_collects_private_names() -> None:
    assert privacy.private_terms(Config.from_json(SETTINGS)) == {
        "me@work.test",
        "laptop@home.test",
        "acme",
        "team",
        "secret-app",
        "team/secret-app",
        "git.work.test",
        "/work/clone",
    }


def test_finds_whole_words_without_repeating_them() -> None:
    objects = [
        ("blob", "notes.md", "about Secret-App."),
        ("blob", "secret-app/x", ""),
        ("blob", "fine.md", "my-secret-app and secret-apps"),
        ("commit", "", "author <me@work.test>"),
    ]
    assert privacy.find_leaks(objects, {"secret-app", "me@work.test"}) == [
        "blob notes.md",
        "blob (name hidden)",
        "commit",
    ]
