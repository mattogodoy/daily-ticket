from unittest.mock import patch, MagicMock
from car_battery import fetch_car_battery, CarBatteryData, CarBatteryError

CARS = [
    {"name": "Tesla", "battery_sensor": "sensor.link_battery_level", "range_sensor": "sensor.link_battery_range"},
    {"name": "Volvo", "battery_sensor": "sensor.volvo_xc40_battery", "range_sensor": "sensor.volvo_xc40_range"},
]


@patch("car_battery.requests.get")
def test_fetch_car_battery_success(mock_get):
    responses = [
        {"state": "76.3"},   # Tesla battery
        {"state": "345.7"},  # Tesla range
        {"state": "45"},     # Volvo battery
        {"state": "125.2"},  # Volvo range
    ]
    mock_get.return_value = MagicMock(
        status_code=200,
        raise_for_status=MagicMock(),
    )
    mock_get.return_value.json.side_effect = responses

    result = fetch_car_battery("http://192.168.1.51:8123", "token", CARS)

    assert isinstance(result, CarBatteryData)
    assert len(result.cars) == 2
    assert result.cars[0].name == "Tesla"
    assert result.cars[0].battery_pct == 76
    assert result.cars[0].range_km == 346
    assert result.cars[1].name == "Volvo"
    assert result.cars[1].battery_pct == 45
    assert result.cars[1].range_km == 125


@patch("car_battery.requests.get")
def test_fetch_car_battery_connection_error(mock_get):
    mock_get.side_effect = ConnectionError("unreachable")

    result = fetch_car_battery("http://192.168.1.51:8123", "token", CARS)

    assert isinstance(result, CarBatteryError)
    assert "unreachable" in result.message
