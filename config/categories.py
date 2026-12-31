"""Channel categories and the YouTube search queries used to discover candidate channels.

Each category is searched with several Bengali + English queries using YouTube's
"channels only" search filter. Candidates are pooled, filtered to Bengali-language
channels, and ranked by subscriber count. Edit freely: the query list is part of the
documented methodology, so keep it under version control.
"""

CATEGORIES: dict[str, list[str]] = {
    "news": ["বাংলা সংবাদ", "খবর", "news bangla", "bangla news live", "সংবাদ টিভি"],
    "politics_talkshow": ["টকশো", "রাজনীতি", "bangla talk show", "রাজনৈতিক বিশ্লেষণ"],
    "entertainment": ["বাংলা বিনোদন", "বিনোদন খবর", "bangla entertainment", "showbiz bangla"],
    "drama_film": ["বাংলা নাটক", "bangla natok", "bangla movie", "শর্ট ফিল্ম"],
    "comedy": ["বাংলা ফানি ভিডিও", "bangla funny video", "কমেডি", "bangla comedy"],
    "sports": ["খেলার খবর", "ক্রিকেট বাংলা", "bangla sports news", "ফুটবল বাংলা"],
    "tech": ["টেক বাংলা", "bangla tech review", "মোবাইল রিভিউ", "প্রযুক্তি"],
    "education": ["বাংলা টিউটোরিয়াল", "শিক্ষা", "bangla education", "এডমিশন প্রস্তুতি"],
    "religion": ["ইসলামিক ওয়াজ", "বাংলা ওয়াজ", "islamic bangla", "হাদিস"],
    "food": ["রান্না", "বাংলা রেসিপি", "bangla cooking", "food review bangla"],
    "lifestyle_vlog": ["বাংলা ভ্লগ", "bangla vlog", "লাইফস্টাইল", "daily vlog bangla"],
    "health": ["স্বাস্থ্য টিপস", "ডাক্তার পরামর্শ", "bangla health tips", "রোগ প্রতিকার"],
    "business_finance": ["ব্যবসা আইডিয়া", "শেয়ার বাজার", "bangla business", "আয় করার উপায়"],
    "travel": ["ভ্রমণ", "bangla travel vlog", "ঘুরে বেড়ানো", "travel bangladesh"],
    "gaming": ["বাংলা গেমিং", "bangla gaming", "free fire bangla", "গেম খেলা"],
}

# Supplementary discovery via the official YouTube Data API (search.list, type=channel,
# order=viewCount, relevanceLanguage=bn) for categories that yt-dlp's relevance-ranked search
# left thin. Each query costs 100 quota units.
API_QUERIES: dict[str, list[str]] = {
    "tech": ["টেক রিভিউ", "bangla tech", "মোবাইল রিভিউ বাংলা", "প্রযুক্তি"],
    "travel": ["ভ্রমণ", "bangla travel vlog", "ট্যুর বাংলা"],
    "comedy": ["বাংলা ফানি ভিডিও", "bangla comedy natok", "হাসির ভিডিও"],
    "drama_film": ["বাংলা নাটক", "bangla natok", "বাংলা সিনেমা", "bangla web series"],
    "business_finance": ["ব্যবসা", "অর্থনীতি", "শেয়ার বাজার"],
}
