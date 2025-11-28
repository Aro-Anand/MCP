# MCP tools
"""
MCP Server Tools - Currency Conversion
This module provides tools exposed via the MCP protocol
"""

import requests
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def get_exchange_rate(from_currency: str = "USD", to_currency: str = "INR") -> Dict[str, Any]:
    """
    Get the current exchange rate between two currencies.
    
    Args:
        from_currency: Source currency code (default: USD)
        to_currency: Target currency code (default: INR)
    
    Returns:
        Dictionary containing rate information
    """
    try:
        # Using free exchange rate API
        url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        if to_currency in data.get("rates", {}):
            rate = data["rates"][to_currency]
            return {
                "success": True,
                "from_currency": from_currency,
                "to_currency": to_currency,
                "rate": rate,
                "last_updated": data.get("date", "N/A")
            }
        else:
            return {
                "success": False,
                "error": f"Currency {to_currency} not found"
            }
    
    except requests.RequestException as e:
        logger.error(f"Error fetching exchange rate: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def convert_currency(
    amount: float,
    from_currency: str = "USD",
    to_currency: str = "INR"
) -> Dict[str, Any]:
    """
    Convert an amount from one currency to another.
    
    Args:
        amount: Amount to convert
        from_currency: Source currency code (default: USD)
        to_currency: Target currency code (default: INR)
    
    Returns:
        Dictionary containing conversion result
    """
    rate_info = get_exchange_rate(from_currency, to_currency)
    
    if not rate_info.get("success"):
        return rate_info
    
    rate = rate_info["rate"]
    converted_amount = amount * rate
    
    return {
        "success": True,
        "original_amount": amount,
        "from_currency": from_currency,
        "converted_amount": round(converted_amount, 2),
        "to_currency": to_currency,
        "exchange_rate": rate,
        "last_updated": rate_info.get("last_updated")
    }


def get_currency_info(currency_code: str = "INR") -> Dict[str, Any]:
    """
    Get information about a specific currency.
    
    Args:
        currency_code: Currency code (e.g., INR, USD, EUR)
    
    Returns:
        Dictionary containing currency information
    """
    currency_names = {
        "USD": "United States Dollar",
        "INR": "Indian Rupee",
        "EUR": "Euro",
        "GBP": "British Pound Sterling",
        "JPY": "Japanese Yen",
        "AUD": "Australian Dollar",
        "CAD": "Canadian Dollar"
    }
    
    if currency_code in currency_names:
        return {
            "success": True,
            "code": currency_code,
            "name": currency_names[currency_code]
        }
    else:
        return {
            "success": False,
            "error": f"Currency {currency_code} not recognized"
        }


# Tool metadata for MCP server
TOOLS_METADATA = [
    {
        "name": "get_exchange_rate",
        "description": "Get the current exchange rate between two currencies",
        "parameters": {
            "type": "object",
            "properties": {
                "from_currency": {
                    "type": "string",
                    "description": "Source currency code (e.g., USD)",
                    "default": "USD"
                },
                "to_currency": {
                    "type": "string",
                    "description": "Target currency code (e.g., INR)",
                    "default": "INR"
                }
            }
        }
    },
    {
        "name": "convert_currency",
        "description": "Convert an amount from one currency to another",
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "number",
                    "description": "Amount to convert"
                },
                "from_currency": {
                    "type": "string",
                    "description": "Source currency code",
                    "default": "USD"
                },
                "to_currency": {
                    "type": "string",
                    "description": "Target currency code",
                    "default": "INR"
                }
            },
            "required": ["amount"]
        }
    },
    {
        "name": "get_currency_info",
        "description": "Get information about a specific currency",
        "parameters": {
            "type": "object",
            "properties": {
                "currency_code": {
                    "type": "string",
                    "description": "Currency code (e.g., INR, USD)",
                    "default": "INR"
                }
            }
        }
    }
]