from httpx import AsyncClient


async def test_ready_when_the_database_answers(client: AsyncClient) -> None:
    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"data": {"ready": True}}
    assert response.headers["x-request-id"]


async def test_an_unknown_address_has_the_error_shape(client: AsyncClient) -> None:
    response = await client.get("/nothing-here")

    error = response.json()["error"]
    assert response.status_code == 404
    assert error["code"] == "HTTP_ERROR"
    assert error["rid"] == response.headers["x-request-id"]
