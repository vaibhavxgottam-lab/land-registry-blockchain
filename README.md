# Land Registry Blockchain

Registers property titles and records ownership transfers on a proof-of-work blockchain.

## Highlights

- One register block per property and one transfer block per sale.
- Rejects duplicate registrations, unknown properties, same-owner transfers and non-positive prices.
- Shows the full ownership history for a property and rebuilds current title from the chain.
- Hash, link and ownership-rule checks detect tampering.

## Run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
python main.py
```

Standard library only.

## How it works

`LandRegistry._events()` replays blocks for a property. `state()` applies registrations and transfers in order. `transfer()` needs the current owner in the block data, and `is_valid()` verifies block hashes, links and replay rules. The demo registers two plots, transfers one, prints its history and tests three invalid operations plus a tamper attempt.

This local chain is for learning the data model. Real land records need identity verification, digital signatures and government-grade ledger infrastructure.

## Structure

```
main.py     blocks, registry logic, validation, demo
requirements.txt
```

## License

MIT
