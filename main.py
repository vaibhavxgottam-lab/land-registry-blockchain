"""Land registry on a blockchain: register property titles and transfer ownership.

Run:  python main.py
"""

import argparse
import hashlib
import json
import time

DIFFICULTY = 2


class Block:
    def __init__(self, index, data, prev_hash, nonce=0, timestamp=None):
        self.index, self.data, self.prev_hash, self.nonce = index, data, prev_hash, nonce
        self.timestamp = time.time() if timestamp is None else timestamp
        self.hash = self.compute_hash()

    def compute_hash(self):
        payload = json.dumps({
            "index": self.index, "timestamp": round(self.timestamp, 4), "data": self.data,
            "prev_hash": self.prev_hash, "nonce": self.nonce,
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()


class LandRegistry:
    def __init__(self, difficulty=DIFFICULTY):
        self.difficulty = difficulty
        self.chain = [Block(0, {"type": "genesis"}, "0" * 64, timestamp=0.0)]

    def _mine(self, data):
        nonce = 0
        while True:
            block = Block(len(self.chain), data, self.chain[-1].hash, nonce)
            if block.hash.startswith("0" * self.difficulty):
                self.chain.append(block)
                return block
            nonce += 1

    def _events(self, property_id=None):
        for block in self.chain[1:]:
            d = block.data
            if property_id is None or d.get("property_id") == property_id:
                yield block

    def state(self, property_id):
        info = None
        for block in self._events(property_id):
            d = block.data
            if d["type"] == "register":
                info = {"property_id": property_id, "owner": d["owner"], "area_sqft": d["area_sqft"],
                        "location": d["location"]}
            elif d["type"] == "transfer":
                if info is None:
                    raise ValueError("Transfer before registration")
                if info["owner"].lower() != d["from"].lower():
                    raise ValueError(f"Transfer must come from the current owner ({info['owner']})")
                info = {**info, "owner": d["to"], "last_price": d["price"]}
        return info

    def register(self, property_id, owner, area_sqft, location):
        if self.state(property_id) is not None:
            raise ValueError(f"Property {property_id} already registered")
        if area_sqft <= 0:
            raise ValueError("Area must be positive")
        return self._mine({"type": "register", "property_id": property_id, "owner": owner,
                           "area_sqft": area_sqft, "location": location})

    def transfer(self, property_id, new_owner, price):
        info = self.state(property_id)
        if info is None:
            raise ValueError(f"Property {property_id} is not registered")
        if info["owner"].lower() == new_owner.lower():
            raise ValueError("New owner must differ from the current owner")
        if price <= 0:
            raise ValueError("Price must be positive")
        return self._mine({"type": "transfer", "property_id": property_id, "from": info["owner"],
                           "to": new_owner, "price": price})

    def history(self, property_id):
        out = []
        for block in self._events(property_id):
            d = block.data
            if d["type"] == "register":
                out.append(f"#{block.index} register {d['owner']} ({d['area_sqft']} sqft, {d['location']})")
            else:
                out.append(f"#{block.index} transfer {d['from']} -> {d['to']} for {d['price']:,}")
        return out

    def is_valid(self):
        for i in range(1, len(self.chain)):
            cur, prev = self.chain[i], self.chain[i - 1]
            if cur.hash != cur.compute_hash() or cur.prev_hash != prev.hash:
                return False
        # Replay ownership rules to catch valid-looking but illegal history.
        try:
            for block in self.chain[1:]:
                d = block.data
                if d["type"] == "transfer":
                    info = self.state(d["property_id"])
                    if info is None:
                        return False
        except ValueError:
            return False
        return True


def main():
    parser = argparse.ArgumentParser(description="Blockchain land registry")
    parser.parse_args()

    registry = LandRegistry()
    registry.register("LR-2026-001", "Ramesh Kumar", 1800, "Jaipur Sector 9")
    registry.register("LR-2026-002", "Sunita Devi", 950, "Udaipur Lake Road")
    registry.transfer("LR-2026-001", "Anita Sharma", 6_500_000)

    for line in registry.history("LR-2026-001"):
        print(line)
    print("Current title:", registry.state("LR-2026-001"))
    for bad in [lambda: registry.transfer("LR-2026-001", "Anita Sharma", 100),          # same owner
                lambda: registry.transfer("LR-2026-999", "Anita Sharma", 100),          # unknown id
                lambda: registry.register("LR-2026-001", "Other", 10, "Nowhere")]:       # duplicate
        try:
            bad()
        except ValueError as exc:
            print("Rejected:", exc)
    print("Chain valid:", registry.is_valid())
    registry.chain[1].data["owner"] = "Fake Owner"
    print("Chain valid after tampering:", registry.is_valid())


if __name__ == "__main__":
    main()
