"""
Input validation utilities.
"""

import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple


class Validators:
    """Input validation utilities."""

    @staticmethod
    def validate_plan_name(name: str) -> Tuple[bool, str]:
        """
        Validate plan name.
        Returns (is_valid, error_message or cleaned_name)
        """
        if not name:
            return False, "Plan name is required"
        
        name = name.strip()
        if len(name) < 3:
            return False, "Plan name must be at least 3 characters"
        if len(name) > 100:
            return False, "Plan name must be less than 100 characters"
        
        return True, name

    @staticmethod
    def validate_duration(duration_str: str) -> Tuple[bool, int | str]:
        """
        Validate plan duration in days.
        Returns (is_valid, duration_int or error_message)
        """
        try:
            duration = int(duration_str.strip())
            if duration <= 0:
                return False, "Duration must be greater than 0"
            if duration > 3650:  # Max 10 years
                return False, "Duration cannot exceed 3650 days (10 years)"
            return True, duration
        except ValueError:
            return False, "Please enter a valid number"

    @staticmethod
    def validate_price(price_str: str) -> Tuple[bool, Decimal | str]:
        """
        Validate plan price.
        Returns (is_valid, price_decimal or error_message)
        """
        try:
            # Remove currency symbols and whitespace
            cleaned = re.sub(r'[$€£¥]', '', price_str).strip()
            price = Decimal(cleaned)
            
            if price <= 0:
                return False, "Price must be greater than 0"
            if price > 99999.99:
                return False, "Price cannot exceed 99,999.99"
            
            # Round to 2 decimal places
            price = price.quantize(Decimal('0.01'))
            return True, price
        except InvalidOperation:
            return False, "Please enter a valid price (e.g., 29.99)"

    @staticmethod
    def validate_currency(currency: str) -> Tuple[bool, str]:
        """
        Validate currency code.
        Returns (is_valid, currency_code or error_message)
        """
        valid_currencies = {"USD", "EUR", "GBP", "CAD", "AUD", "JPY", "CNY"}
        currency = currency.strip().upper()
        
        if currency not in valid_currencies:
            return False, f"Invalid currency. Supported: {', '.join(sorted(valid_currencies))}"
        
        return True, currency

    @staticmethod
    def validate_telegram_username(username: str) -> Tuple[bool, str]:
        """
        Validate Telegram username.
        Returns (is_valid, cleaned_username or error_message)
        """
        if not username:
            return True, ""  # Username is optional
        
        # Remove @ if present
        username = username.lstrip('@').strip()
        
        if len(username) < 5:
            return False, "Username must be at least 5 characters"
        if len(username) > 32:
            return False, "Username cannot exceed 32 characters"
        
        # Check format: alphanumeric and underscores only
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]{4,31}$', username):
            return False, "Invalid username format"
        
        return True, username

    @staticmethod
    def validate_chat_id(chat_id: str) -> Tuple[bool, int | str]:
        """
        Validate Telegram chat ID.
        Returns (is_valid, chat_id_int or error_message)
        """
        try:
            # Chat IDs can be negative for groups/channels
            chat_id_int = int(chat_id.strip())
            return True, chat_id_int
        except ValueError:
            return False, "Invalid chat ID"

    @staticmethod
    def validate_file_upload(file_size: int, file_name: str) -> Tuple[bool, str]:
        """
        Validate file for upload.
        Returns (is_valid, error_message if invalid)
        """
        max_size = 10 * 1024 * 1024  # 10 MB
        allowed_extensions = {'jpg', 'jpeg', 'png', 'pdf'}
        
        if file_size > max_size:
            return False, f"File too large. Maximum size is {max_size // (1024*1024)}MB"
        
        if '.' in file_name:
            ext = file_name.rsplit('.', 1)[1].lower()
            if ext not in allowed_extensions:
                return False, f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        
        return True, ""

    @staticmethod
    def validate_broadcast_message(message: str) -> Tuple[bool, str]:
        """
        Validate broadcast message.
        Returns (is_valid, error_message if invalid)
        """
        if not message:
            return False, "Message cannot be empty"
        
        message = message.strip()
        
        if len(message) < 10:
            return False, "Message must be at least 10 characters"
        if len(message) > 4096:
            return False, "Message cannot exceed 4096 characters (Telegram limit)"
        
        return True, message

    @staticmethod
    def sanitize_html(text: str) -> str:
        """
        Sanitize text for Telegram HTML formatting.
        Escapes special characters.
        """
        replacements = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    @staticmethod
    def format_price(price: Decimal | float, currency: str = "USD") -> str:
        """Format price for display."""
        symbols = {
            "USD": "$",
            "EUR": "€",
            "GBP": "£",
            "JPY": "¥",
            "CNY": "¥",
        }
        symbol = symbols.get(currency, currency + " ")
        return f"{symbol}{float(price):.2f}"
