from geotrek_mcp.geotrek_client import strip_html


def test_strip_html_removes_tags():
    assert strip_html("<b>En coeur de parc</b>") == "En coeur de parc"


def test_strip_html_converts_br_to_newlines_and_trims_blank_lines():
    raw = "Ligne 1<br/>\r\n<br/>\r\nLigne 2 <a href=\"https://x\">lien</a>"
    result = strip_html(raw)
    assert result == "Ligne 1\nLigne 2 lien"


def test_strip_html_handles_none_and_empty():
    assert strip_html(None) == ""
    assert strip_html("") == ""


def test_strip_html_collapses_repeated_spaces():
    assert strip_html("a   b") == "a b"
