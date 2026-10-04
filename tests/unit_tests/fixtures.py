"""Response bodies shaped like the Searlo API's own formatters."""

BASE_URL = "https://api.searlo.tech/api/v1"

WEB = {
    "searchParameters": {
        "q": "best crm for startups",
        "type": "web",
        "gl": "us",
        "hl": "en",
        "num": 3,
        "page": 1,
    },
    "page": 1,
    "nextPage": 2,
    "previousPage": None,
    "totalResults": 1830000,
    "organic": [
        {
            "position": 1,
            "title": "The 10 best CRMs for startups in 2026",
            "link": "https://example.com/best-crm",
            "snippet": "We compared pricing, setup time and integrations.",
            "description": "We compared pricing, setup time and integrations.",
            "displayedLink": "example.com",
            "domain": "example.com",
            "favicon": "https://example.com/favicon.ico",
            "date": "2026-09-12",
        },
        {
            "position": 2,
            "title": "CRM for small teams",
            "link": "https://example.org/crm",
            "snippet": "A short guide.",
            "domain": "example.org",
        },
    ],
    "credits": 1,
}

NEWS = {
    "searchParameters": {
        "q": "ecb rate decision",
        "type": "news",
        "gl": "us",
        "num": 1,
        "page": 1,
    },
    "news": [
        {
            "position": 1,
            "title": "ECB holds rates",
            "link": "https://news.example.com/ecb",
            "snippet": "The bank kept its deposit rate unchanged.",
            "description": "The bank kept its deposit rate unchanged.",
            "source": "Example News",
            "date": "2026-10-02",
            "thumbnail": None,
        }
    ],
    "credits": 1,
}

IMAGES = {
    "searchParameters": {"q": "red panda", "type": "images"},
    "images": [
        {
            "position": 1,
            "title": "Red panda",
            "imageUrl": "https://img.example.com/panda.jpg",
            "thumbnailUrl": "https://img.example.com/panda-t.jpg",
            "width": 1200,
            "height": 800,
            "source": "example.com",
            "sourceUrl": "https://example.com/pandas",
        }
    ],
    "credits": 1,
}

MAPS = {
    "searchParameters": {"q": "coffee shops in austin", "type": "maps"},
    "places": [
        {
            "position": 1,
            "title": "Example Coffee",
            "address": "100 Congress Ave, Austin, TX",
            "latitude": 30.2649,
            "longitude": -97.7444,
            "rating": 4.7,
            "reviews": 1290,
            "price": "$$",
            "category": "Coffee shop",
            "phone": "+1 512-555-0100",
            "website": "https://examplecoffee.com",
            "openState": "Open until 6 PM",
            "cid": "1234567890",
            "featureId": "0x8644b5a2e3f1d2a1:0x1a2b3c4d5e6f7081",
        }
    ],
}

SHOPPING = {
    "success": True,
    "searchParameters": {"q": "trail running shoes", "type": "shopping"},
    "shopping": [
        {
            "position": 1,
            "title": "Trail Runner 5",
            "price": "$129.99",
            "originalPrice": "$149.99",
            "discount": "13% off",
            "merchant": "Example Outdoor",
            "shipping": "Free delivery",
            "returns": None,
            "rating": 4.6,
            "ratingCount": 812,
            "thumbnail": "https://img.example.com/shoe.jpg",
            "link": "https://shop.example.com/trail-runner-5",
        }
    ],
}
