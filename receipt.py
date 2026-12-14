"""Read-only smoke test. Requires only Python 3 and public HTTPS."""
import argparse
import json
import os
import time
import re
from decimal import Decimal
from urllib.request import Request, urlopen

RPC = 'https://api.mainnet-beta.solana.com'
WSOL = 'So11111111111111111111111111111111111111112'
USDC = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
MARKET = 'https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd&include_last_updated_at=true'
POOLS = f'https://api.geckoterminal.com/api/v2/networks/solana/tokens/{WSOL}/pools'
def fetch(url, payload=None):
    req = Request(url, data=json.dumps(payload).encode() if payload else None,
                  headers={'Content-Type': 'application/json', 'User-Agent': 'AssetReceipt/0.1'})
    if url == MARKET and (key := os.getenv('COINGECKO_API_KEY')):
        pro = os.getenv('COINGECKO_PLAN') == 'pro'
        if pro:
            req.full_url = url.replace('api.coingecko.com', 'pro-api.coingecko.com')
        req.add_header('x-cg-pro-api-key' if pro else 'x-cg-demo-api-key', key)
    with urlopen(req, timeout=12) as res:
        return json.load(res, parse_float=Decimal)
def rpc(method, params):
    reply = fetch(RPC, dict(jsonrpc='2.0', id=1, method=method, params=params))
    if 'error' in reply:
        raise ValueError(reply['error'].get('message', 'Solana RPC error'))
    return reply.get('result')
def deltas(meta):
    if meta.get('err') is not None:
        raise ValueError('Transaction failed')
    totals = {}
    for side, sign in [('preTokenBalances', -1), ('postTokenBalances', 1)]:
        if side not in meta or meta[side] is None:
            raise ValueError('RPC did not return both token balance snapshots')
        for row in meta[side]:
            owner = row.get('owner')
            mint = row['mint']
            if not owner or mint not in (WSOL, USDC):
                continue
            amt = row['uiTokenAmount']
            key = (owner, mint)
            totals[key] = totals.get(key, Decimal(0)) + sign * Decimal(amt['amount']).scaleb(-amt['decimals'])
    return {
        owner: dict(wrapped_sol=str(totals[owner, WSOL]), usdc=str(totals[owner, USDC]))
        for owner in sorted({owner for owner, _ in totals})
        if totals.get((owner, WSOL), 0) * totals.get((owner, USDC), 0) < 0
    }
def receipt(signature):
    if not re.fullmatch(r'[1-9A-HJ-NP-Za-km-z]{80,90}', signature):
        raise ValueError('Expected a public Solana transaction signature')
    transaction = rpc('getTransaction', [signature, dict(encoding='jsonParsed',
                      commitment='finalized', maxSupportedTransactionVersion=1)])
    if not transaction or not transaction.get('meta'):
        raise ValueError('Finalized transaction or metadata not found')
    deltas_found = deltas(transaction['meta'])
    if not deltas_found:
        raise ValueError('No opposing wrapped SOL and USDC token deltas in this transaction')
    context = dict(not_a_quote=True, price_source=MARKET, provider='CoinGecko',
                   mark_explanation='Current reference price applied to absolute historical deltas. Do not sum rows. Not historical proceeds, current holdings or a quote.')
    try:
        market = fetch(MARKET)['solana']
        price = Decimal(str(market['usd']))
        updated = int(market['last_updated_at'])
        if not price.is_finite() or price <= 0 or not 0 <= time.time() - updated <= 900:
            raise ValueError('Stale or invalid price')
        context.update(sol_usd=str(price), price_updated_unix=updated,
                       observed_wsol_mark_usd=[str((abs(Decimal(r['wrapped_sol'])) * price).quantize(Decimal('.01'))) for r in deltas_found.values()])
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
        context.update(sol_usd=None, price_status='Unavailable or stale; no valuation produced.')
    try:
        pool = next(row['attributes'] for row in fetch(POOLS)['data'] if row['type']=='pool' and row['attributes']['name'] in ('SOL / USDC','USDC / SOL'))
        context.update(example_pool=pool['name'], example_pool_reserves_usd=pool['reserve_in_usd'], pool_source=POOLS,
                       pool_link='https://www.geckoterminal.com/solana/pools/'+pool['address'])
    except (OSError, ValueError, KeyError, StopIteration, TypeError):
        context.update(example_pool_reserves_usd=None, pool_status='Unavailable')
    return dict(
        chain='Solana mainnet', slot=transaction['slot'],
        proof='https://explorer.solana.com/tx/'+signature,
        mints={'wrapped_sol': WSOL, 'usdc': USDC},
        historical_token_changes=list(deltas_found.values()),
        interpretation='Observed per-owner net token deltas, not confirmed swap legs or accessible proceeds.',
        current_balance='unknown; this smoke test intentionally does not query an owner balance',
        wallet_control='not checked',
        market_context=context,
    )
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('signature')
    args = parser.parse_args()
    try:
        print(json.dumps(receipt(args.signature), indent=2))
    except (ValueError, OSError, KeyError, StopIteration) as exc:
        parser.exit(1, f'Receipt unavailable: {exc}\n')
