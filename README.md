# Solana Asset Receipt
### TTECH Global Group · Long Tail: Analytics, Data & Media

A read-only command-line tool that turns a public Solana transaction signature into a receipt for finalized wrapped SOL and USDC changes. The receipt shows those on-chain changes separately from a timestamped CoinGecko USD price reference. It does not check current balances or determine who can access funds.

## Run the demo

Python 3.10+ with HTTPS access. No dependencies, purchase or wallet connection.

    python receipt.py f3vjFGsV3Kx5sbJ4Rt7FKNjp3omB2Qx2NVhNdcrf9WfdpktFgbtWMBwt9rH9W3KLwajYrAJmHuNN8CLauGftsu8
    python -m unittest -v

This signature is a public sample unrelated to the project owner's wallet. If a provider is rate-limited, see the dated capture in [live-receipt.json](live-receipt.json) and run the local tests. Never paste private keys or seed phrases. The optional environment variables in [.env.example](.env.example) can be set in your shell; the app does not load that file automatically. For a CoinGecko Demo key, export COINGECKO_API_KEY. For a Pro key, also set COINGECKO_PLAN=pro. Never commit a real key. This build was tested on the public endpoints, not with a paid or event-issued key.

## How CoinGecko API is used

[CoinGecko](https://www.coingecko.com/en/api) provides SOL/USD and its update time. The tool uses that price to calculate a separate reference mark for the size of each observed wrapped SOL change. It withholds the mark if the price is missing or more than 15 minutes old. GeckoTerminal supplies example SOL/USDC pool reserves for context only. A mark is not a quote or a historical sale price, and reserves are not executable liquidity. Each market value includes source attribution.

## How Solana is used

Solana's finalized getTransaction response supplies the slot, exact token mint addresses, and raw pre/post balances. The tool groups by the token account owner recorded in those snapshots and compares wrapped SOL and USDC changes. Opposing deltas are evidence of a change in two assets, not a reconstruction of all swap legs. Rows can describe different sides or legs and should not be summed. This prototype supports the wrapped SOL/USDC pair only. It does not query today's wallet holdings, verify authorization, solicit keys, or sign or broadcast transactions.

## What was built during Long Tail

The standalone Solana receipt and the CoinGecko-based reference mark were built and tested on Dec 10, 2026, during the event. The earlier ETH-Hunter project is not part of this submission. The prototype makes deterministic checks and does not claim to use an LLM.

## Demo captures

![Finalized Solana evidence](01-chain-evidence.png)

![CoinGecko reference mark and unknown balance](02-market-context.png)
