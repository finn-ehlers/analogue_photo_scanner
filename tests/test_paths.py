from app.core.paths import sanitize_folder_name, unique_directory


def test_sanitize_folder_name() -> None:
    assert sanitize_folder_name("Urlaub 1994") == "Urlaub_1994"
    assert sanitize_folder_name('Familie: Oma?') == "Familie_Oma"
    assert sanitize_folder_name("  hello. ") == "hello"
    assert sanitize_folder_name("CON") == "_CON"


def test_unique_directory(tmp_path) -> None:
    first = unique_directory(tmp_path, "Urlaub_1994")
    first.mkdir()
    second = unique_directory(tmp_path, "Urlaub_1994")
    assert second.name == "Urlaub_1994_2"
