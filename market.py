"""
سیستم بازار و تجارت بازی شاهان پارسی
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
import uuid

@dataclass
class TradeOffer:
    offer_id: str
    seller_id: int
    resource_give: str
    amount_give: float
    resource_want: str
    amount_want: float
    created_at: datetime
    active: bool = True


class Market:
    def __init__(self, economy_manager):
        self.economy = economy_manager
        self.offers: Dict[str, TradeOffer] = {}

    def create_offer(self, seller_id: int, give_res: str, give_amount: float,
                     want_res: str, want_amount: float) -> Optional[str]:
        """ایجاد پیشنهاد تجارت"""
        cost = {give_res: give_amount}
        if not self.economy.can_afford(seller_id, cost):
            return None

        # قفل کردن منابع (کسر موقت)
        self.economy.spend(seller_id, cost)

        offer_id = str(uuid.uuid4())[:8]
        offer = TradeOffer(
            offer_id=offer_id,
            seller_id=seller_id,
            resource_give=give_res,
            amount_give=give_amount,
            resource_want=want_res,
            amount_want=want_amount,
            created_at=datetime.now()
        )
        self.offers[offer_id] = offer
        return offer_id

    def accept_offer(self, buyer_id: int, offer_id: str) -> bool:
        """پذیرش پیشنهاد تجارت"""
        offer = self.offers.get(offer_id)
        if not offer or not offer.active or offer.seller_id == buyer_id:
            return False

        cost = {offer.resource_want: offer.amount_want}
        if not self.economy.can_afford(buyer_id, cost):
            return False

        # انتقال منابع
        self.economy.spend(buyer_id, cost)
        self.economy.add_resources(buyer_id, {offer.resource_give: offer.amount_give})
        self.economy.add_resources(offer.seller_id, {offer.resource_want: offer.amount_want})

        offer.active = False
        return True

    def cancel_offer(self, user_id: int, offer_id: str) -> bool:
        offer = self.offers.get(offer_id)
        if not offer or offer.seller_id != user_id or not offer.active:
            return False

        # بازگرداندن منابع
        self.economy.add_resources(user_id, {offer.resource_give: offer.amount_give})
        offer.active = False
        return True

    def list_offers(self, limit: int = 10) -> List[TradeOffer]:
        active = [o for o in self.offers.values() if o.active]
        return sorted(active, key=lambda x: x.created_at, reverse=True)[:limit]

    def format_offers(self) -> str:
        offers = self.list_offers()
        if not offers:
            return "🏪 بازار فعلاً خالی است."

        lines = ["🏪 پیشنهادهای فعال بازار:\n"]
        for o in offers:
            lines.append(
                f"🆔 `{o.offer_id}` | "
                f"{o.amount_give:.0f} {o.resource_give} ➡️ "
                f"{o.amount_want:.0f} {o.resource_want}"
            )
        return "\n".join(lines)
