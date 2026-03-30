from unittest.mock import patch, MagicMock
from reservoir import fetch_reservoir, ReservoirData, ReservoirError


@patch("reservoir.requests.get")
def test_fetch_reservoir_success(mock_get):
    responses = [
        {"state": "62.5"},      # level
        {"state": "2026-03-15"},  # date
    ]
    mock_get.return_value = MagicMock(
        status_code=200,
        raise_for_status=MagicMock(),
    )
    mock_get.return_value.json.side_effect = responses

    result = fetch_reservoir(
        "http://192.168.1.51:8123", "token",
        "sensor.nivel_valmayor", "sensor.fecha_actualizacion_valmayor",
    )

    assert isinstance(result, ReservoirData)
    assert result.level == "62.5"
    assert result.updated == "2026-03-15"


@patch("reservoir.requests.get")
def test_fetch_reservoir_connection_error(mock_get):
    mock_get.side_effect = ConnectionError("unreachable")

    result = fetch_reservoir(
        "http://192.168.1.51:8123", "token",
        "sensor.nivel_valmayor", "sensor.fecha_actualizacion_valmayor",
    )

    assert isinstance(result, ReservoirError)
    assert "unreachable" in result.message
