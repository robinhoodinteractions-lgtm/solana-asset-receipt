import time
import unittest
from unittest.mock import patch
import receipt as r

SIG='1'*88
def row(mint, count, decimals):
    return {'owner':'demo','mint':mint,'uiTokenAmount':{'amount':str(count),'decimals':decimals}}
META={'err':None,'preTokenBalances':[row(r.WSOL,0,9),row(r.USDC,10000000,6)],
      'postTokenBalances':[row(r.WSOL,500000000,9),row(r.USDC,0,6)]}

class ReceiptTests(unittest.TestCase):
    def test_exact_token_deltas(self):
        self.assertEqual(r.deltas(META)['demo'], {'wrapped_sol':'0.500000000','usdc':'-10.000000'})
    def test_failed_transaction(self):
        with self.assertRaises(ValueError): r.deltas({'err':{'InstructionError':[]}})
    def test_missing_metadata(self):
        with self.assertRaises(ValueError): r.deltas({'err':None})
    def test_invalid_signature(self):
        with self.assertRaises(ValueError): r.receipt('not a signature')
    @patch('receipt.rpc', return_value={'slot':1,'meta':META})
    @patch('receipt.fetch')
    def test_price_drives_reference_mark(self, fetch, _rpc):
        fetch.side_effect=[{'solana':{'usd':60,'last_updated_at':int(time.time())}}, {'data':[]}]
        result=r.receipt(SIG)
        self.assertEqual(result['market_context']['observed_wsol_mark_usd'],['30.00'])
        self.assertIn('unknown', result['current_balance'])
        self.assertEqual(result['wallet_control'],'not checked')
    @patch('receipt.rpc', return_value={'slot':1,'meta':META})
    @patch('receipt.fetch', side_effect=[{'solana':{'usd':60,'last_updated_at':1}},OSError])
    def test_stale_market_does_not_erase_chain_evidence(self, _fetch, _rpc):
        result=r.receipt(SIG)
        self.assertIsNone(result['market_context']['sol_usd'])
        self.assertNotIn('observed_wsol_mark_usd',result['market_context'])
        self.assertEqual(len(result['historical_token_changes']),1)
