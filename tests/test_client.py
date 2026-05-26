"""Unit tests for FapiClient (HTTP layer)."""

import httpx
import pytest
import respx

from fapi_mcp.client import FapiClient, FapiAuthError, FapiBlockedError

from tests.fixtures import (
    ANALOG_LIST_RESPONSE,
    APPLICABILITY_RESPONSE,
    MANUFACTURER_LIST_RESPONSE,
    PARAMETER_LIST_RESPONSE,
    PRODUCT_NUMBER_LIST_RESPONSE,
)


BASE_URL = "https://fapi.iisis.ru/fapi/v2"
STATIC_URL = "https://static.fapi.iisis.ru/fapi/v2"
TEST_KEY = "test-key-uuid"


@pytest.fixture
def client():
    return FapiClient(api_key=TEST_KEY)


@respx.mock
async def test_client_passes_api_key_as_ui_query_param(client):
    route = respx.get(f"{BASE_URL}/manufacturerList").mock(
        return_value=httpx.Response(200, json=MANUFACTURER_LIST_RESPONSE)
    )
    await client.list_manufacturers()
    assert route.called
    assert route.calls.last.request.url.params["ui"] == TEST_KEY


@respx.mock
async def test_list_manufacturers_returns_clean_records(client):
    respx.get(f"{BASE_URL}/manufacturerList").mock(
        return_value=httpx.Response(200, json=MANUFACTURER_LIST_RESPONSE)
    )
    result = await client.list_manufacturers()
    assert len(result) == 2
    assert result[0] == {"name": "MANN-FILTER", "normalized_name": "MANNFILTER", "db_id": 11617}


@respx.mock
async def test_find_article_numbers_returns_flat_list(client):
    respx.get(f"{BASE_URL}/productNumberList").mock(
        return_value=httpx.Response(200, json=PRODUCT_NUMBER_LIST_RESPONSE)
    )
    result = await client.find_article_numbers("w75")
    assert result == ["w753", "W753", "w 75/3", "w-753"]


@respx.mock
async def test_find_cross_references_flattens_composite_response(client):
    respx.get(f"{BASE_URL}/analogList").mock(
        return_value=httpx.Response(200, json=ANALOG_LIST_RESPONSE)
    )
    result = await client.find_cross_references("w753")
    # Expected: one entry per analog row, with resolved brand + article + rating.
    assert len(result) == 2
    first = result[0]
    assert first["source_brand"] == "MANN-FILTER"
    assert first["source_article"] == "W 75/3"
    assert first["cross_brand"] == "ALCO"
    assert first["cross_article"] == "SP-1039"
    assert first["positive_ratings"] == 3
    assert first["negative_ratings"] == 0


@respx.mock
async def test_find_cross_references_filters_by_min_confidence(client):
    respx.get(f"{BASE_URL}/analogList").mock(
        return_value=httpx.Response(200, json=ANALOG_LIST_RESPONSE)
    )
    result = await client.find_cross_references("w753", min_confidence=2)
    # Only the first row has rp=3 (>= 2). The second has rp=0.
    assert len(result) == 1
    assert result[0]["cross_brand"] == "ALCO"


@respx.mock
async def test_get_part_attributes_unwraps_p_envelope(client):
    respx.get(f"{BASE_URL}/productParameterList").mock(
        return_value=httpx.Response(200, json=PARAMETER_LIST_RESPONSE)
    )
    result = await client.get_part_attributes("10100", manufacturer_id=13007)
    assert result == [
        {"key": "Weight, g", "value": "200"},
        {"key": "Height, mm", "value": "100"},
    ]


@respx.mock
async def test_find_vehicles_for_part_returns_structured(client):
    respx.get(f"{BASE_URL}/productApplicabilityList").mock(
        return_value=httpx.Response(200, json=APPLICABILITY_RESPONSE)
    )
    result = await client.find_vehicles_for_part("AG+251", manufacturer_id=12738)
    assert "makes" in result and "models" in result and "modifications" in result
    assert result["makes"][0]["name"] == "TOYOTA"
    assert result["models"][0]["name"] == "CAMRY"


def test_get_part_image_url_returns_static_host(client):
    url = client.image_url("w753", manufacturer_id=11617, width=300)
    assert url.startswith(STATIC_URL + "/imageList")
    assert "mfi=11617" in url
    assert "n=w753" in url
    assert "width=300" in url
    assert "ui=" not in url  # imageList is public


@respx.mock
async def test_client_raises_on_401(client):
    respx.get(f"{BASE_URL}/manufacturerList").mock(
        return_value=httpx.Response(401, json={"m": [{"d": "bad key"}]})
    )
    with pytest.raises(FapiAuthError):
        await client.list_manufacturers()


@respx.mock
async def test_client_raises_on_403(client):
    respx.get(f"{BASE_URL}/manufacturerList").mock(
        return_value=httpx.Response(403, json={"m": [{"d": "blocked"}]})
    )
    with pytest.raises(FapiBlockedError):
        await client.list_manufacturers()
