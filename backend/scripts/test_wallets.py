import asyncio
import httpx


async def test():
    async with httpx.AsyncClient() as client:
        # Login
        r = await client.post("http://localhost:8000/api/auth/login", json={"password": "1234"})
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # List wallets
        r = await client.get("http://localhost:8000/api/wallets", headers=headers)
        wallets = r.json()["wallets"]
        print("Wallets:")
        for w in wallets:
            print(f"  {w['name']}: {w['balance']} IQD")

        # Transfer
        r = await client.post(
            "http://localhost:8000/api/wallets/transfer",
            headers=headers,
            json={"from_wallet": "الخزنة الرئيسية", "to_wallet": "الخزنة الفرعية", "amount": 100000, "note": "رأس مال"},
        )
        print(f"\nTransfer: {r.json()['message']}")

        # Check wallets again
        r = await client.get("http://localhost:8000/api/wallets", headers=headers)
        wallets = r.json()["wallets"]
        print("\nAfter transfer:")
        for w in wallets:
            print(f"  {w['name']}: {w['balance']} IQD")

        # Transactions
        r = await client.get(
            "http://localhost:8000/api/wallets/الخزنة الرئيسية/transactions",
            headers=headers,
        )
        txns = r.json()["transactions"]
        print(f"\nTransactions for الخزنة الرئيسية: {len(txns)}")
        for t in txns[:3]:
            print(f"  {t['type']} {t['amount']} - {t['description']}")


asyncio.run(test())
