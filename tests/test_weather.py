from weather import wmo_to_weather

def test_clear_sky():
    emoji, text = wmo_to_weather(0)
    assert emoji == "☀"
    assert text == "Clear"

def test_partly_cloudy():
    emoji, text = wmo_to_weather(2)
    assert emoji == "🌤"
    assert text == "Pt.Cloudy"

def test_overcast():
    emoji, text = wmo_to_weather(3)
    assert emoji == "⛅"
    assert text == "Cloudy"

def test_rain():
    emoji, text = wmo_to_weather(61)
    assert emoji == "🌧"
    assert text == "Rain"

def test_snow():
    emoji, text = wmo_to_weather(71)
    assert emoji == "🌨"
    assert text == "Snow"

def test_thunderstorm():
    emoji, text = wmo_to_weather(95)
    assert emoji == "⛈"
    assert text == "T-Storm"

def test_fog():
    emoji, text = wmo_to_weather(45)
    assert emoji == "🌫"
    assert text == "Fog"

def test_unknown_code():
    emoji, text = wmo_to_weather(999)
    assert emoji == "?"
    assert text == "Unknown"
