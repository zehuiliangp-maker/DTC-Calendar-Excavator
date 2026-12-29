"""Static report text for readers that extract HTML without running JavaScript."""

from html import escape


def _line(tag, *parts):
    text = " · ".join(str(part) for part in parts if part is not None and part != "")
    return f"<{tag}>{escape(text)}</{tag}>"


def _label(name, value):
    return f"{name} {value}" if value is not None and value != "" else ""


def _dates(record, prefix=""):
    start, end = prefix + "start", prefix + "end"
    if start in record or end in record:
        return f"{record.get(start) or 'unknown'} to {record.get(end) or 'unknown'}"
    return ""


def _refs(record):
    ids = [record.get("source_id"), *record.get("refs", [])]
    return " ".join(f"[{key}]" for key in dict.fromkeys(ids) if key)


def _details(record):
    """Use the same fields for a campaign and a single model's release phase."""
    yield _line("p", _dates(record), record.get("discount"),
                record.get("featured_offer"), _refs(record))
    if "product_offer" in record:
        offer = record["product_offer"]
        yield _line("p", offer["scope"], offer["offer"], _refs(offer))
    if record.get("preorder_start") or record.get("price_deadline"):
        yield _line("p", _label("Preorders opened", record.get("preorder_start")),
                    _label("Offer price deadline", record.get("price_deadline")))
    for sub in record.get("subcampaigns", []):
        yield _line("p", "Subcampaign", sub["name"], _dates(sub), _refs(sub))
    for sale in record.get("flash_sales", []):
        yield _line("p", "Flash Sale", sale["id"], _dates(sale), sale.get("timing"),
                    _label("Duration", sale.get("duration")),
                    _label("Observed", sale.get("observed")), _refs(sale))
    for benefit in record.get("benefits", []):
        yield _line("p", benefit["category"], benefit["title"], benefit.get("detail"),
                    _dates(benefit), _label("Redeem", _dates(benefit, "redeem_")),
                    _label("Draw", benefit.get("draw_date")), _label("Code", benefit.get("code")),
                    _label("Subscriber price from", benefit.get("subscriber_price_from")),
                    _label("Observed", benefit.get("observed_on")), _refs(benefit))
    for product in record.get("products", []):
        sku = _label("SKU", product.get("sku"))
        if sku and product.get("sku_source_id"):
            sku += f" [{product['sku_source_id']}]"
        yield _line("p", product["name"], product["price"], product.get("kind"),
                    product.get("price_type"), product.get("condition"), product.get("label"),
                    _label("Round", product.get("round_id")),
                    _label("Observed", product.get("observed_on")), _refs(product),
                    sku, _label("Variant", product.get("variant_id")))


def transcript(data: dict) -> str:
    """Render a non-visual, offline record of the calendar and its evidence."""
    meta = data["metadata"]
    lines = [
        '<article id="report-transcript" hidden aria-hidden="true">',
        _line("h1", meta["brand"], meta["market"], "Marketing calendar", _dates(meta["period"])),
        _line("p", meta["timezone"], meta["currency"], _label("Compiled", meta.get("compiled")),
              meta.get("scope")),
    ]
    for campaign in data["campaigns"]:
        lines.append(_line("h2", "Campaign", campaign["id"], campaign["name"]))
        lines.extend(_details(campaign))
    for release in data["new_releases"]:
        lines.append(_line("h2", "New release", release["name"]))
        for model in release["models"]:
            lines.append(_line("h3", model["name"], model["id"]))
            if model.get("specs"):
                lines.append(_line("p", *model["specs"], model.get("spec_url")))
            if model.get("headline"):
                offer = model["headline"]
                lines.append(_line("p", offer["value"], offer.get("qualifier"), _refs(offer)))
            for phase in model["phases"]:
                name = "Pre-Launch" if phase["type"] == "pre_launch" else "Official Launch"
                lines.append(_line("h4", name))
                lines.extend(_details(phase))

    coverage = data["coverage"]
    lines.append(_line("h2", "Coverage", coverage["status"]))
    for gap in coverage.get("gaps", []):
        lines.append(_line("p", gap))
    lines.append(_line("h2", "Interpretation"))
    for decision in data["decisions"]:
        lines.append(_line("p", decision["subject"], *decision.get("round_ids", []),
                           decision["reason"], _refs(decision)))
    lines.append(_line("h2", "Sources and excerpts"))
    for source in data["sources"]:
        lines.append(_line("h3", f"[{source['id']}]", source["kind"], source.get("title"),
                           _label("Published", source.get("published")),
                           _label("Archived", source.get("archived_at"))))
        lines.append(_line("p", source["url"], _label("Original", source.get("original_url"))))
        lines.append(_line("blockquote", source["excerpt"]))
    lines.append("</article>")
    return "\n".join(lines)
