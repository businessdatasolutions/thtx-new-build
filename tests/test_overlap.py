from hulp.overlap import gelijke_zinnen


def test_acht_gelijke_woorden():
    assert gelijke_zinnen("a b c d e f g h i", "x a b c d e f g h y") == ["a b c d e f g h"]


def test_hoofdletters_en_leestekens_tellen_niet():
    assert gelijke_zinnen("A, b. C d e f g H!", "a b c d e f g h") == ["a b c d e f g h"]


def test_zeven_is_te_weinig():
    assert gelijke_zinnen("a b c d e f g x", "a b c d e f g y") == []
