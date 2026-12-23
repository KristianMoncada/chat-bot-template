"""The assistant's tools: Python functions Gemini can automatically call."""

from shared.leads import save_lead


def make_tools(config: dict) -> list:
    biz = config["business"]
    faqs = config.get("faqs", [])
    booking = config.get("booking", {})

    def search_faqs(query: str) -> str:
        """Search the business's FAQ list. Use this for questions about prices, insurance, policies, parking, etc.

        Args:
            query: The visitor's question or its key words, e.g. "insurance" or "parking".
        """
        words = {w.strip("?.,!").lower() for w in query.split() if len(w) > 2}
        scored = []
        for faq in faqs:
            text = (faq["question"] + " " + faq["answer"]).lower()
            score = sum(1 for w in words if w in text)
            if score:
                scored.append((score, faq))
        scored.sort(key=lambda pair: pair[0], reverse=True)

        matches = [faq for _, faq in scored[:3]] or faqs
        if not matches:
            return "No FAQs are set up for this business."
        return "\n\n".join(f"Q: {f['question']}\nA: {f['answer']}" for f in matches)

    def get_business_info() -> str:
        """Get the business's hours, address, phone, email and list of services."""
        hours = "\n".join(f"  {day}: {t}" for day, t in config.get("hours", {}).items())
        services = ", ".join(biz.get("services", []))
        return (
            f"Name: {biz['name']}\n"
            f"Phone: {biz.get('phone', 'n/a')}\n"
            f"Email: {biz.get('email', 'n/a')}\n"
            f"Address: {biz.get('address', 'n/a')}\n"
            f"Timezone: {biz.get('timezone', 'n/a')}\n"
            f"Services: {services or 'n/a'}\n"
            f"Hours:\n{hours or '  n/a'}"
        )

    def get_booking_link() -> str:
        """Get the link where visitors book an appointment. Use it when someone wants to book or schedule."""
        if not booking.get("link"):
            return f"Online booking isn't set up. Visitors can call {biz.get('phone', 'the office')}."
        note = booking.get("note", "")
        return f"Booking link: {booking['link']}\n{note}".strip()

    def capture_lead(name: str, phone: str = "", email: str = "", reason: str = "") -> str:
        """Save a visitor's contact details so the team can follow up. Only call this after the visitor agreed to share them.

        Args:
            name: The visitor's name.
            phone: Their phone number, if they gave one.
            email: Their email address, if they gave one.
            reason: A short note on what they need, e.g. "wants a whitening quote".
        """
        if not phone and not email:
            return "Not saved: ask the visitor for a phone number or an email first."
        save_lead({"name": name, "phone": phone, "email": email, "reason": reason}, biz["name"])
        return "Lead saved. Tell the visitor the team will reach out soon."

    return [search_faqs, get_business_info, get_booking_link, capture_lead]
