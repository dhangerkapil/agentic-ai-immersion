"""Synthetic, read-only claims tool. No customer records or external transactions."""
CLAIMS = {
    'SYN-CLM-0042': {'claim_id': 'SYN-CLM-0042', 'insurer': 'Fabrikam Insurance',
                     'state': 'awaiting_documents', 'missing': ['repair_estimate'],
                     'payout_authorized': False},
}


def lookup_claim(claim_id: str) -> dict:
    if claim_id not in CLAIMS:
        raise ValueError('Unknown synthetic claim ID.')
    return dict(CLAIMS[claim_id], missing=list(CLAIMS[claim_id]['missing']))
