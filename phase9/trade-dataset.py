# trade_dataset.py

trade_prompts = [
    {
        "id": 6,
        "prompt": "Extract key attributes from the trade confirmation document.",
        "document": {
            "document_type": "Confirmation",
            "entity": {
                "party1": {
                    "name": "[party1]",
                    "address": "Confirmation ADDRESS"
                },
                "party2": {
                    "name": "[party2]"
                }
            },
            "confirmation_details": {
                "confirmation_date": "Date",
                "transaction_reference_number": "XXXXXXXXXXXX",
                "uti": "[●]",
                "usi": "[●]"
            },
            "transaction_details": {
                "trade_date": "Sep 16 2014",
                "transaction_fee": {
                    "amount": "USD 5,000.00",
                    "payment_date": "Sep 16 2014"
                },
                "effective_date": "Dec 16 2014",
                "buyer": "[party1]",
                "seller": "[party2]",
                "currency_option_style": "European",
                "currency_option_type": "Straddle",
                "currency_amount": "EUR 10,000,000.00",
                "counter_currency_amount": "An amount in USD calculated on the basis of the Currency Amount at the Strike",
                "strike": "As defined below",
                "expiration_date": "Mar 16 2015",
                "expiration_time": "10:00 a.m. New York time",
                "automatic_exercise": "Applicable",
                "settlement_date": "Mar 16 2015",
                "settlement": "Deliverable",
                "premium_payment_date": "Dec 16 2014",
                "special_conditions": [
                    {
                        "description": "This Transaction (a Straddle) is composed of two 'Underlying Options'..."
                    }
                ]
            },
            "definitions": {
                "premium": {
                    "description": "An amount in USD as determined by the Calculation Agent...",
                    "method": "Black-Scholes Model"
                },
                "strike": {
                    "description": "The single Strike Price on both Underlying Option 1 and Underlying Option 2...",
                    "note": "Delta Neutral Strike"
                },
                "calculation_agent": "[party1]"
            },
            "contact_information": {
                "attention": "FX Operations",
                "fax_number": "212 428 3338"
            }
        },
        "expected": {
            "document_type": "Confirmation",
            "party1": "[party1]",
            "party2": "[party2]",
            "trade_date": "Sep 16 2014",
            "effective_date": "Dec 16 2014",
            "buyer": "[party1]",
            "seller": "[party2]",
            "currency_amount": "EUR 10,000,000.00",
            "expiration_date": "Mar 16 2015",
            "settlement_date": "Mar 16 2015",
            "settlement": "Deliverable",
            "premium_method": "Black-Scholes Model",
            "calculation_agent": "[party1]"
        }
    }
]

# Example evaluation function
def evaluate_response(response, expected):
    score = 0
    total = len(expected)
    for key, val in expected.items():
        if str(val).lower() in str(response).lower():
            score += 1
    return (score / total) * 100

# Example usage
sample_response = """
Trade Confirmation:
Type: Confirmation
Party1: [party1]
Party2: [party2]
Trade Date: Sep 16 2014
Effective Date: Dec 16 2014
Buyer: [party1], Seller: [party2]
Currency Amount: EUR 10,000,000.00
Expiration Date: Mar 16 2015
Settlement Date: Mar 16 2015
Settlement: Deliverable
Premium Method: Black-Scholes Model
Calculation Agent: [party1]
"""
print(evaluate_response(sample_response, trade_prompts[0]["expected"]))
