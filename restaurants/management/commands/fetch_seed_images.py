"""Download freely licensed food photos from Wikimedia Commons for the demo menus.

Run once by a developer; the results are committed to restaurants/seed_images/
together with CREDITS.md (author + license for every photo, as the licenses
require). `seed_menus` then attaches them to dishes and restaurants.

    python manage.py fetch_seed_images            # only missing photos
    python manage.py fetch_seed_images --only plov --refresh
"""
import html
import json
import re
import shutil
import subprocess
import sys
import ssl
import time
import urllib.parse
import urllib.error
import urllib.request
from io import BytesIO

from django.core.management.base import BaseCommand

from .seed_menus import RESTAURANT_IMAGES, RESTAURANTS, SEED_IMAGE_DIR, dish_image_key

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "FreshRouteDemoSeeder/1.0 (educational food-delivery demo; seed images)"
WIDTH = 640

# Better search terms where the dish name alone finds the wrong things.
# Each key can try several queries in order.
QUERIES = {
    # Kyrgyz / Central Asian
    "kuurdak": ["Kuurdak", "Kuyrdak", "fried lamb potatoes Kazakh"],
    "beshbarmak": ["Beshbarmak", "Beshbarmak dish"],
    "plov": ["Osh palov", "Uzbek pilaf plate", "Plov dish"],
    "faiza-plov": ["Uzbek plov plate", "Palov plate", "Plov dish"],
    "wedding-plov": ["Wedding plov", "Plov in kazan"],
    "plov-with-kazy": ["Palov with qazi", "Wedding pilaf Uzbek", "Uzbek pilaf plate"],
    "manty": ["Manti Uzbek plate", "Manti steamed dumplings", "Manty Kazakh"],
    "lamb-shashlyk": ["Shashlik lamb", "Shashlik"],
    "chicken-shashlyk": ["Chicken shashlik", "Chicken kebab skewers"],
    "lyulya-kebab": ["Lula kebab", "Lyulya kebab"],
    "shorpo": ["Shorpo soup", "Shurpa soup", "Shurpa"],
    "chuchpara": ["Chuchvara", "Chuchvara soup", "dumpling soup"],
    "achichuk": ["Achichuk", "Shakarob salad", "tomato onion salad"],
    "funchoza-salad": ["Funchoza", "glass noodle salad"],
    "samsa": ["Samsa tandoor", "Samsa pastry", "Samsa Uzbek"],
    "lepyoshka": ["Tandyr non", "Uzbek non bread", "Lepyoshka"],
    "boorsok": ["Boorsok", "Baursak"],
    "kymyz": ["Kumis drink", "Kumis bowl", "Kymyz"],
    "maksym": ["Boza drink glass", "Boza", "Bozo drink"],
    "chalap": ["Chalap drink", "Ayran glass", "Doogh"],
    "oromo": ["Oromo dish", "Khanum", "Hanum dish Uzbek"],
    "lagman": ["Lagman noodles", "Laghman", "Lagman"],
    "guiru-lagman": ["Guiru lagman", "Laghman Uyghur", "Lagman noodles"],
    "boso-lagman": ["Boso lagman", "Fried lagman", "fried noodles beef"],
    "ganfan": ["Rice with stir fried beef vegetables", "Gaifan", "Beef stir fry rice plate"],
    "pelmeni": ["Pelmeni", "Pelmeni sour cream"],
    "ashlyan-fu": ["Ashlan-fu", "Ashlyam-fu", "cold noodle soup"],
    "chak-chak": ["Chak-chak", "Chak-chak dessert"],
    "kurut": ["Kurut", "Qurut"],
    "kompot": ["Glass of compote berries", "Kompot drink glass"],
    "ayran": ["Ayran drink glass", "Glass of ayran", "Ayran cup"],
    "black-tea": ["Teapot black tea cup", "Pot of tea"],
    "green-tea": ["Green tea teapot", "Green tea cup"],
    # Burgers & fast food
    "ali-classic-burger": ["Cheeseburger", "Hamburger"],
    "classic-cheeseburger": ["Cheeseburger", "Hamburger cheese"],
    "double-cheeseburger": ["Double cheeseburger"],
    "bbq-bacon-burger": ["Bacon burger", "Bacon cheeseburger"],
    "spicy-jalapeno-burger": ["Jalapeño burger", "Jalapeno burger", "Hamburger"],
    "crispy-chicken-burger": ["Chicken burger", "Fried chicken sandwich"],
    "beyond-veggie-burger": ["Veggie burger", "Vegetarian burger"],
    "chicken-strips": ["Chicken strips", "Chicken tenders"],
    "chicken-wings": ["Buffalo wings", "Chicken wings"],
    "chicken-nuggets": ["Chicken nuggets"],
    "classic-combo": ["Burger and fries", "Hamburger french fries"],
    "double-combo": ["Burger fries meal", "Hamburger french fries"],
    "french-fries": ["French fries", "Pommes frites"],
    "cheese-fries": ["Cheese fries"],
    "sweet-potato-fries": ["Sweet potato fries basket", "Sweet potato fries plate"],
    "onion-rings": ["Onion rings plate", "Onion rings basket", "Fried onion rings"],
    "chocolate-milkshake": ["Chocolate milkshake"],
    "vanilla-milkshake": ["Vanilla milkshake", "Milkshake"],
    "chocolate-brownie": ["Chocolate brownie", "Brownie"],
    # Drinks
    "cola": ["Glass of cola with ice", "Cola glass ice", "Coca-Cola bottle drink"],
    "cola-zero": ["Coca-Cola Zero can", "Coke Zero", "Cola can"],
    "fanta": ["Fanta orange bottle", "Fanta"],
    "sprite": ["Sprite can", "Lemon-lime soda glass"],
    "water": ["Glass of water", "Mineral water bottle glass"],
    "fresh-orange-juice": ["Orange juice glass"],
    "jarritos-mango": ["Jarritos", "Mango soda"],
    "ramune-soda": ["Ramune"],
    "kombucha": ["Kombucha in a glass", "Kombucha jar"],
    "horchata": ["Horchata"],
    "mint-lemonade": ["Mint lemonade", "Lemonade mint"],
    "san-pellegrino-limonata": ["Lemonade glass", "Limonata"],
    "espresso": ["Espresso crema cup", "Espresso shot"],
    "cappuccino": ["Cappuccino"],
    "iced-caramel-latte": ["Iced coffee glass straw", "Iced latte glass"],
    "matcha-latte": ["Matcha latte"],
    "green-detox-juice": ["Green juice", "Green smoothie"],
    "berry-blast-smoothie": ["Strawberry smoothie glass", "Smoothie glass berries", "Fruit smoothie"],
    # Pizza / Italian
    "margherita": ["Pizza Margherita"],
    "pepperoni": ["Pepperoni pizza"],
    "quattro-formaggi": ["Pizza quattro formaggi", "Four cheese pizza"],
    "diavola": ["Pizza diavola", "Salami pizza"],
    "funghi-e-tartufo": ["Mushroom pizza", "Pizza funghi"],
    "nutella-pizza": ["Nutella pizza", "Pizza Nutella"],
    "garlic-focaccia": ["Focaccia"],
    "burrata-tomatoes": ["Burrata"],
    "arancini": ["Arancini"],
    "tiramisu": ["Tiramisu"],
    # Bakery
    "butter-croissant": ["Croissant"],
    "pain-au-chocolat": ["Pain au chocolat"],
    "cinnamon-roll": ["Cinnamon roll"],
    "new-york-cheesecake": ["New York cheesecake", "Cheesecake"],
    "honey-cake": ["Medovik", "Honey cake Medovik"],
    # Bowls & salads
    "teriyaki-salmon-bowl": ["Poke bowl salmon", "Salmon poke"],
    "falafel-power-bowl": ["Falafel bowl", "Falafel plate"],
    "chicken-burrito-bowl": ["Burrito bowl"],
    "caesar-salad": ["Caesar salad"],
    "greek-salad": ["Greek salad"],
    "tabbouleh": ["Tabbouleh"],
    # Mexican
    "al-pastor-taco": ["Tacos al pastor"],
    "carne-asada-taco": ["Carne asada tacos"],
    "crispy-fish-taco": ["Fish tacos"],
    "mushroom-taco": ["Vegetarian tacos", "Tacos"],
    "chicken-burrito": ["Burrito"],
    "veggie-burrito": ["Vegetarian burrito", "Burrito"],
    "nachos-guacamole": ["Nachos guacamole", "Guacamole chips"],
    "elote": ["Elote", "Grilled corn on the cob"],
    # Japanese
    "tonkotsu-ramen": ["Tonkotsu ramen"],
    "spicy-miso-ramen": ["Miso ramen"],
    "shoyu-veggie-ramen": ["Shoyu ramen"],
    "gyoza": ["Gyoza"],
    "edamame": ["Edamame"],
    # Middle Eastern
    "chicken-shawarma-wrap": ["Shawarma wrap", "Shawarma"],
    "beef-shawarma-plate": ["Shawarma plate", "Shawarma"],
    "hummus": ["Hummus"],
    "falafel": ["Falafel"],
    "baklava": ["Baklava"],
    # Restaurant cover photos (ambience, not the real venues)
    "rest-aliburger": ["Burger and fries", "Cheeseburger fries"],
    "rest-nomad": ["Kyrgyz cuisine", "Beshbarmak", "Yurt interior Kyrgyzstan"],
    "rest-navat": ["Kyrgyz national cuisine", "Dastorkon", "Kyrgyz food table"],
    "rest-faiza": ["Plov kazan", "Plov cauldron", "Lagman"],
    "rest-napoli": ["Wood-fired pizza oven", "Pizza oven Naples"],
    "rest-silk-road": ["Pilaf cauldron", "Uzbek pilaf cooking"],
    "rest-green-bowl": ["Buddha bowl", "Salad bowl"],
    "rest-sweet-crumb": ["Bakery croissants display", "Pastry shop window"],
    "rest-taco-fuego": ["Tacos al pastor", "Taqueria"],
    "rest-tokyo-ramen": ["Tonkotsu ramen bowl", "Bowl of ramen"],
    "rest-beirut": ["Shawarma", "Lebanese mezze"],
    "rest-artisan-burger": ["Gourmet hamburger plate", "Burger fries plate"],
}

ALLOWED_LICENSES = re.compile(r"^(cc0|cc[- ]by(-sa)?( \d\.\d)?|public domain|pd)", re.I)
TAG = re.compile(r"<[^>]+>")
# Skip photos of other brands' products and plants that share a dish's name.
BLOCKED_TITLES = re.compile(r"burger king|mcdonald|kfc|wendy|subway|starbucks|heuchera|logo|menu board", re.I)


def all_keys():
    keys = {dish_image_key(dish[0]) for spec in RESTAURANTS for dishes in spec["menu"].values() for dish in dishes}
    keys.update(RESTAURANT_IMAGES.values())
    return sorted(keys)


class Command(BaseCommand):
    help = "Download freely licensed photos for the demo menus from Wikimedia Commons."

    def add_arguments(self, parser):
        parser.add_argument("--only", nargs="*", help="Image keys to fetch.")
        parser.add_argument("--refresh", action="store_true", help="Replace photos that already exist.")
        parser.add_argument("--skip", type=int, default=0, help="Skip the first N good results (to try another photo).")

    def handle(self, *args, only=None, refresh=False, skip=0, **options):
        SEED_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        credits_path = SEED_IMAGE_DIR / "credits.json"
        credits = json.loads(credits_path.read_text(encoding="utf-8")) if credits_path.exists() else {}
        self.context = ssl.create_default_context()

        missing = []
        for key in only or all_keys():
            target = SEED_IMAGE_DIR / f"{key}.jpg"
            if target.exists() and not refresh:
                continue
            queries = QUERIES.get(key) or [key.replace("-", " ")]
            found = None
            try:
                for query in queries:
                    found = self.search(query, skip)
                    if found:
                        break
                    time.sleep(1)
            except Exception as error:  # network trouble: skip this one, keep going
                self.stdout.write(self.style.WARNING(f"  error     {key}: {error}"))
                missing.append(key)
                continue
            if not found:
                missing.append(key)
                self.stdout.write(self.style.WARNING(f"  no photo  {key}"))
                continue
            try:
                self.save_jpeg(found["thumb"], target)
            except Exception as error:
                self.stdout.write(self.style.WARNING(f"  error     {key}: {error}"))
                missing.append(key)
                continue
            credits[key] = {k: found[k] for k in ("title", "author", "license", "page")}
            credits_path.write_text(json.dumps(credits, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")
            self.stdout.write(f"  saved     {key:<28} {found['title'][:60]}")
            time.sleep(1.5)  # be gentle with the API

        credits_path.write_text(json.dumps(credits, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        self.write_credits_md(credits)
        if missing:
            self.stdout.write(self.style.WARNING(f"No photo found for: {', '.join(missing)}"))
        self.stdout.write(self.style.SUCCESS("Done."))

    def get(self, url):
        if not getattr(self, "use_curl", False):
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(request, context=self.context, timeout=30) as response:
                    return response.read()
            except urllib.error.URLError as error:
                if not isinstance(getattr(error, "reason", None), ssl.SSLError) or not shutil.which("curl"):
                    raise
                # Python's certificate bundle doesn't trust this network (common behind
                # company proxies). curl on Windows uses the system certificate store,
                # still verifying certificates.
                self.stdout.write(self.style.WARNING("  Python SSL check failed; using curl with the system certificate store."))
                self.use_curl = True
        args = ["curl", "-sSfL", "--max-time", "30", "-A", USER_AGENT]
        if sys.platform == "win32":
            args.append("--ssl-no-revoke")  # revocation server is often unreachable; the certificate is still checked
        for attempt in range(4):
            result = subprocess.run(args + [url], capture_output=True)
            if result.returncode == 0:
                return result.stdout
            time.sleep(5 * 2 ** attempt)  # usually rate limiting: back off and retry
        raise RuntimeError(f"curl failed ({result.returncode}): {result.stderr.decode(errors='replace')[:200]}")

    def search(self, query, skip=0):
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 15,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": WIDTH,
        }
        data = json.loads(self.get(f"{API}?{urllib.parse.urlencode(params)}"))
        pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        good = 0
        for page in pages:
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata", {})
            license_name = meta.get("LicenseShortName", {}).get("value", "")
            if BLOCKED_TITLES.search(page.get("title", "")):
                continue
            if info.get("mime") != "image/jpeg" or not ALLOWED_LICENSES.match(license_name.strip()):
                continue
            width, height = info.get("width", 0), info.get("height", 0)
            if width < 600 or not (0.5 <= height / max(width, 1) <= 1.05):
                continue  # too small, or portrait
            if good < skip:
                good += 1
                continue
            author = html.unescape(TAG.sub("", meta.get("Artist", {}).get("value", "Unknown"))).strip()
            return {
                "title": page["title"],
                "thumb": info.get("thumburl") or info["url"],
                "page": info.get("descriptionurl", ""),
                "license": license_name,
                "author": " ".join(author.split())[:120] or "Unknown",
            }
        return None

    def save_jpeg(self, url, target):
        from PIL import Image

        image = Image.open(BytesIO(self.get(url))).convert("RGB")
        if image.width > WIDTH:
            image = image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.LANCZOS)
        image.save(target, "JPEG", quality=80, optimize=True, progressive=True)

    def write_credits_md(self, credits):
        lines = [
            "# Photo credits",
            "",
            "Demo photos from [Wikimedia Commons](https://commons.wikimedia.org/), used under their",
            "free licenses (resized to 640px). They show the dish type, not the real restaurants' food.",
            "",
            "| File | Photo | Author | License |",
            "|---|---|---|---|",
        ]
        for key, c in sorted(credits.items()):
            title = c["title"].replace("File:", "").replace("|", "/")
            lines.append(f"| `{key}.jpg` | [{title}]({c['page']}) | {c['author'].replace('|', '/')} | {c['license']} |")
        (SEED_IMAGE_DIR / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
