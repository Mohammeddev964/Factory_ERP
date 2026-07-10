import asyncio
import httpx


async def test():
    tests = [
        ("1234", "1234"),
        ("740241ASD", "740241ASD"),
        ("نجوم@2025", "نجوم@2025"),
        ("مينا@2025", "مينا@2025"),
        ("اداري_نجوم", "اداري_نجوم"),
        ("اداري_مينا", "اداري_مينا"),
    ]

    async with httpx.AsyncClient() as client:
        for pw, label in tests:
            r = await client.post("http://localhost:8000/api/auth/login", json={"password": pw})
            if r.status_code == 200:
                data = r.json()
                print(f"OK: {label} -> {data['user']['role']} / {data['user']['username']}")
            else:
                print(f"FAIL: {label} -> {r.json()}")


asyncio.run(test())
