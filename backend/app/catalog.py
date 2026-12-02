from dataclasses import dataclass

# Fixed demonstration conversion rate, not a live exchange rate.
USD_TO_INR = 85.0
CURRENCY = "INR"
CLOTHING_SIZES = ("M", "L", "XL", "2XL", "3XL")
SHOE_SIZES = ("6", "7", "8", "9", "10")
SLIPPER_SIZES = ("6", "7", "8", "9", "10")
ALL_SIZE_OPTIONS = set(CLOTHING_SIZES + SHOE_SIZES + SLIPPER_SIZES)

def usd_to_inr(amount: float) -> float:
    return round(float(amount) * USD_TO_INR, 2)

def base_product_id(product_id: str) -> str:
    return str(product_id).split("::", 1)[0]

def selected_size(product_id: str) -> str | None:
    parts = str(product_id).split("::", 1)
    return parts[1] if len(parts) == 2 else None

@dataclass(frozen=True)
class Product:
    product_id: str
    name: str
    price_usd: float
    category: str
    brand_tier: int
    image_url: str = ""
    in_stock: bool = True
    available_quantity: int = 30
    brand: str = "Unbranded"
    fit: str = ""
    sizes: tuple[str, ...] = ()
    color: str = ""
    rating: float = 4.3
    review_count: int = 128
    description: str = "A great everyday choice from a trusted brand."
    kind: str = ""

PRODUCTS: dict[str, Product] = {}

def add(pid, name, price, category, brand, image, *, fit="", sizes=(), color="", tier=2, stock=30, rating=4.3, reviews=128, description=""):
    PRODUCTS[pid] = Product(pid, name, price, category, tier, image, stock > 0, stock, brand, fit, tuple(sizes), color, rating, reviews, description or f"{name} from {brand}. A demo catalogue listing with size and product details.")

# Product photos use real Unsplash photography. The local SVG renderer remains as a fallback endpoint.
U = "https://images.unsplash.com/"
# 10 branded sneakers / shoes, in varied colors and styles
shoes = [
("PUMA Smashic White Sneakers", "PUMA", 27.99, "White", "photo-1542291026-7eec264c27ff"),
("Nike Court Vision Low White Sneakers", "Nike", 42.99, "White", "photo-1542291026-7eec264c27ff"),
("Adidas Runfalcon Black Running Shoes", "Adidas", 34.99, "Black", "photo-1460353581641-37baddab0fa2"),
("Campus Men’s Oxyfit Sports Shoes", "Campus", 19.99, "Navy", "photo-1495555961986-6d4c1ecb7be3"),
("Skechers Go Run Style Shoes", "Skechers", 49.99, "Black/White", "photo-1460353581641-37baddab0fa2"),
("Red Tape White Casual Sneakers", "Red Tape", 29.99, "White", "photo-1495555961986-6d4c1ecb7be3"),
("PUMA Anzarun Lite Red Sneakers", "PUMA", 32.99, "Red", "photo-1542291026-7eec264c27ff"),
("Nike Revolution Running Shoes", "Nike", 44.99, "Black", "photo-1460353581641-37baddab0fa2"),
("Adidas Grand Court White Sneakers", "Adidas", 39.99, "White/Green", "photo-1495555961986-6d4c1ecb7be3"),
("Woodland Outdoor Lace-Up Shoes", "Woodland", 45.99, "Brown", "photo-1525966222134-fcfa99b8ae77"),
]
for i,(name,brand,price,color,img) in enumerate(shoes,1):
    add(f"snk{i:03}", name, price, "shoes", brand, U+img, sizes=SHOE_SIZES, color=color, stock=20+i, rating=round(4.0+(i%7)*0.1,1), reviews=95+i*37, description=f"Comfort-focused {color.lower()} footwear by {brand}. Select shoe size 6–10 before adding to cart.")

# 10 branded clogs / Crocs-style clogs
clogs = [
("Crocs Classic Clog", "Crocs", 39.99, "Navy"),
("Crocs Bayaband Clog", "Crocs", 44.99, "White/Navy"),
("Crocs Classic All-Terrain Clog", "Crocs", 49.99, "Black"),
("Crocs LiteRide 360 Clog", "Crocs", 54.99, "Grey"),
("Crocs Crocband Clog", "Crocs", 42.99, "Blue"),
("Crocs Classic Platform Clog", "Crocs", 49.99, "White"),
("Crocs Bistro Clog", "Crocs", 44.99, "Black"),
("Crocs Echo Clog", "Crocs", 59.99, "Stone"),
("Crocs Classic Printed Clog", "Crocs", 43.99, "Printed"),
("Crocs Duet Max Clog", "Crocs", 52.99, "Black/Grey"),
]
for i,(name,brand,price,color) in enumerate(clogs,1):
    add(f"cl{i:03}", name, price, "crocs-slippers", brand, U+"photo-1562273138-f46be4ebdf33", sizes=SHOE_SIZES, color=color, stock=15+i, rating=round(4.1+(i%6)*0.1,1), reviews=110+i*41, description=f"Crocs-style clog/slipper by {brand}; easy to clean and comfortable for casual wear. Choose size 6–10.")

# 10 branded slippers / sandals
slippers = [
("PUMA Divecat V2 Slides", "PUMA", 14.99, "Black"),
("Adidas Adilette Aqua Slides", "Adidas", 17.99, "Black/White"),
("Nike Victori One Slides", "Nike", 24.99, "Black"),
("Skechers Foamies Slides", "Skechers", 19.99, "Navy"),
("Crocs Mellow Recovery Slide", "Crocs", 29.99, "Bone"),
("Bata Comfit Casual Slippers", "Bata", 7.99, "Brown"),
("Campus Everyday Slides", "Campus", 8.99, "Black"),
("PUMA Cool Cat 2.0 Slides", "PUMA", 18.99, "White/Black"),
("Adidas Adilette Comfort Slides", "Adidas", 22.99, "Blue"),
("Woodland Casual Sandals", "Woodland", 24.99, "Tan"),
]
for i,(name,brand,price,color) in enumerate(slippers,1):
    add(f"sl{i:03}", name, price, "slippers", brand, U+"photo-1603487742131-4160ec999306", sizes=SLIPPER_SIZES, color=color, stock=18+i, rating=round(4.0+(i%7)*0.1,1), reviews=70+i*31, description=f"Casual {color.lower()} slides or sandals from {brand}. Choose footwear size 6–10.")

# 10 shirts, trusted brands
shirts = [
("PUMA Essentials Logo T-Shirt", "PUMA", 8.99, "Black", "Regular Fit"),
("Nike Sportswear Club T-Shirt", "Nike", 11.99, "White", "Loose Fit"),
("Adidas Essentials 3-Stripes T-Shirt", "Adidas", 10.99, "Black", "Regular Fit"),
("U.S. Polo Assn. Solid Polo Shirt", "U.S. Polo Assn.", 13.99, "Navy", "Regular Fit"),
("Flying Machine Printed Casual Shirt", "Flying Machine", 12.99, "Blue", "Regular Fit"),
("Roadster Checked Casual Shirt", "Roadster", 10.99, "Green Check", "Regular Fit"),
("Max Solid Cotton T-Shirt", "Max", 5.99, "Olive", "Regular Fit"),
("Levi's Graphic Logo T-Shirt", "Levi's", 14.99, "Grey", "Loose Fit"),
("Allen Solly Casual Shirt", "Allen Solly", 15.99, "Light Blue", "Regular Fit"),
("Peter England Formal Shirt", "Peter England", 16.99, "White", "Regular Fit"),
]
for i,(name,brand,price,color,fit) in enumerate(shirts,1):
    img = "photo-1521572163474-6864f9cf17ab" if i%2 else "photo-1596755094514-f87e34085b2c"
    add(f"sh{i:03}", name, price, "shirts", brand, U+img, fit=fit, sizes=CLOTHING_SIZES, color=color, stock=22+i, rating=round(4.0+(i%7)*0.1,1), reviews=120+i*43, description=f"Everyday {color.lower()} shirt from {brand}. Available in M, L, XL, 2XL and 3XL.")

# 10 jeans / trousers, branded labels and varied fits
jeans = [
("Levi's 511 Slim Fit Jeans", "Levi's", 29.99, "Blue", "Slim Fit"),
("Flying Machine Mid-Rise Straight Jeans", "Flying Machine", 19.99, "Blue", "Straight Fit"),
("Roadster Loose Fit Denim Jeans", "Roadster", 17.99, "Light Blue", "Loose Fit"),
("U.S. Polo Assn. Straight Fit Jeans", "U.S. Polo Assn.", 24.99, "Dark Blue", "Straight Fit"),
("Nike Sportswear Woven Trousers", "Nike", 26.99, "Black", "Loose Fit"),
("Adidas Essentials Track Pants", "Adidas", 19.99, "Black", "Regular Fit"),
("PUMA Essentials Sweatpants", "PUMA", 18.99, "Grey", "Regular Fit"),
("Max Straight Fit Jeans", "Max", 12.99, "Dark Blue", "Straight Fit"),
("Wrangler Regular Fit Jeans", "Wrangler", 27.99, "Indigo", "Regular Fit"),
("Lee Cooper Loose Fit Jeans", "Lee Cooper", 23.99, "Black", "Loose Fit"),
]
for i,(name,brand,price,color,fit) in enumerate(jeans,1):
    img = "photo-1542272604-787c3835535d" if i%2 else "photo-1541099649105-f69ad21f3246"
    add(f"je{i:03}", name, price, "jeans", brand, U+img, fit=fit, sizes=CLOTHING_SIZES, color=color, stock=18+i, rating=round(4.0+(i%7)*0.1,1), reviews=90+i*39, description=f"{fit} {color.lower()} denim/trousers from {brand}. Sizes M, L, XL, 2XL and 3XL.")

# 10 hoodies and jackets
outerwear = [
("PUMA Essentials Hoodie", "PUMA", 16.99, "Black", "hoodies"),
("Nike Club Fleece Hoodie", "Nike", 24.99, "Grey", "hoodies"),
("Adidas 3-Stripes Hoodie", "Adidas", 21.99, "Grey", "hoodies"),
("Roadster Lightweight Bomber Jacket", "Roadster", 19.99, "Olive", "jackets"),
("Flying Machine Denim Jacket", "Flying Machine", 22.99, "Blue", "jackets"),
("U.S. Polo Assn. Denim Jacket", "U.S. Polo Assn.", 27.99, "Blue", "jackets"),
("Levi's Trucker Denim Jacket", "Levi's", 49.99, "Blue", "jackets"),
("Max Zip-Up Hoodie", "Max", 11.99, "Navy", "hoodies"),
("Campus Casual Track Jacket", "Campus", 18.99, "Black", "jackets"),
("Allen Solly Casual Jacket", "Allen Solly", 29.99, "Tan", "jackets"),
]
for i,(name,brand,price,color,category) in enumerate(outerwear,1):
    img = "photo-1556821840-3a63f95609a7" if category=="hoodies" else "photo-1551028719-00167b16eac5"
    add(f"ow{i:03}", name, price, category, brand, U+img, fit="Regular Fit", sizes=CLOTHING_SIZES, color=color, stock=12+i, rating=round(4.0+(i%7)*0.1,1), reviews=75+i*34, description=f"Comfortable {color.lower()} {category[:-1]} from {brand}. Available in M, L, XL, 2XL and 3XL.")

# Additional pieces so the demo has 10 hoodies and 10 jackets individually.
extra_outerwear = [
("PUMA Better Essentials Hoodie", "PUMA", 19.99, "Cream", "hoodies"),
("Nike Sportswear Pullover Hoodie", "Nike", 26.99, "Navy", "hoodies"),
("Adidas Essentials Fleece Hoodie", "Adidas", 22.99, "Black", "hoodies"),
("Roadster Printed Zip Hoodie", "Roadster", 13.99, "Charcoal", "hoodies"),
("Max Fleece Pullover Hoodie", "Max", 10.99, "Maroon", "hoodies"),
("Levi's Trucker Denim Jacket - Black", "Levi's", 52.99, "Black", "jackets"),
("Wrangler Casual Denim Jacket", "Wrangler", 34.99, "Indigo", "jackets"),
("Roadster Quilted Lightweight Jacket", "Roadster", 21.99, "Olive", "jackets"),
("PUMA Essentials Track Jacket", "PUMA", 25.99, "Black", "jackets"),
("Roadster Oversized Pullover Hoodie", "Roadster", 15.99, "Grey", "hoodies"),
]
for i,(name,brand,price,color,category) in enumerate(extra_outerwear,11):
    img = "photo-1556821840-3a63f95609a7" if category == "hoodies" else "photo-1551028719-00167b16eac5"
    add(f"ox{i:03}", name, price, category, brand, U+img, fit="Regular Fit", sizes=CLOTHING_SIZES, color=color, stock=14+i, rating=round(4.0+(i%7)*0.1,1), reviews=80+i*29, description=f"Comfortable {color.lower()} {category[:-1]} from {brand}. Sizes M, L, XL, 2XL and 3XL.")

# 10 shorts / joggers
bottoms = [
("Nike Dri-FIT Training Shorts", "Nike", 17.99, "Black"),
("Adidas Essentials 3-Stripes Shorts", "Adidas", 14.99, "Black"),
("PUMA Active Woven Shorts", "PUMA", 12.99, "Navy"),
("Roadster Cotton Casual Shorts", "Roadster", 9.99, "Beige"),
("Max Everyday Knit Shorts", "Max", 6.99, "Grey"),
("Flying Machine Denim Shorts", "Flying Machine", 12.99, "Blue"),
("U.S. Polo Assn. Chino Shorts", "U.S. Polo Assn.", 16.99, "Khaki"),
("Levi's Casual Denim Shorts", "Levi's", 24.99, "Blue"),
("Campus Sports Shorts", "Campus", 8.99, "Black"),
("Decathlon Domyos Training Shorts", "Decathlon", 10.99, "Black"),
]
for i,(name,brand,price,color) in enumerate(bottoms,1):
    add(f"bt{i:03}", name, price, "shorts", brand, U+"photo-1591195853828-11db59a44f6b", fit="Regular Fit", sizes=CLOTHING_SIZES, color=color, stock=18+i, rating=round(4.0+(i%7)*0.1,1), reviews=60+i*27, description=f"Everyday {color.lower()} shorts from {brand}. Sizes M, L, XL, 2XL and 3XL.")

# Additional grocery, personal care, bags, snacks, drinks and perfumes for a fuller demo storefront.
extras = [
("gr001","Fortune Basmati Rice 1kg",2.49,"grocery","Fortune","photo-1586201375761-83865001e31c"),
("gr002","India Gate Classic Basmati Rice 1kg",3.49,"grocery","India Gate","photo-1586201375761-83865001e31c"),
("gr003","Aashirvaad Whole Wheat Atta 5kg",3.99,"grocery","Aashirvaad","photo-1627485937980-221c88ac04f9"),
("gr004","Fortune Chakki Fresh Atta 5kg",3.79,"grocery","Fortune","photo-1627485937980-221c88ac04f9"),
("gr005","Tata Sampann Moong Dal 1kg",2.49,"grocery","Tata Sampann","photo-1515543904379-3d757abe72e4"),
("gr006","Tata Sampann Chana Dal 1kg",2.29,"grocery","Tata Sampann","photo-1515543904379-3d757abe72e4"),
("gr007","Amul Taaza Milk 1L",0.99,"grocery","Amul","photo-1563636619-e9143da7973b"),
("gr008","Tata Salt 1kg",0.49,"grocery","Tata","photo-1604908176997-125f25cc6f3d"),
("gr009","Maggi 2-Minute Noodles Pack",0.39,"grocery","Maggi","photo-1612929633738-8fe44f7ec841"),
("gr010","Tata Tea Gold 250g",2.29,"grocery","Tata Tea","photo-1556679343-c7306c1976bc"),
("pc001","Parachute Coconut Hair Oil",3.49,"hair care","Parachute","photo-1608571423902-eed4a5ad8108"),
("pc002","Dabur Amla Hair Oil",3.99,"hair care","Dabur","photo-1556228720-195a672e8a03"),
("pc003","Indulekha Bringha Oil",6.99,"hair care","Indulekha","photo-1608248543803-ba4f8c70ae0b"),
("bg001","PUMA Everyday Backpack",14.99,"bags","PUMA","photo-1553062407-98eeb64c6a62"),
("bg002","Adidas Laptop Backpack",19.99,"bags","Adidas","photo-1553062407-98eeb64c6a62"),
("bg003","Skybags Casual Backpack",12.99,"bags","Skybags","photo-1553062407-98eeb64c6a62"),
("sn001","Lay's Classic Salted Chips",1.29,"snacks","Lay's","photo-1566478989037-eec170784d0b"),
("sn002","Kurkure Masala Munch",1.19,"snacks","Kurkure","photo-1621447504864-d8686e12698c"),
("sn003","Bingo! Mad Angles",1.19,"snacks","Bingo!","photo-1518013431117-eb1465fa5752"),
("dr001","Coca-Cola 750ml",1.29,"cold drinks","Coca-Cola","photo-1629203849820-fdd70d49c38e"),
("dr002","Sprite 750ml",1.29,"cold drinks","Sprite","photo-1513558161293-cdaf765ed2fd"),
("dr003","Thums Up 750ml",1.29,"cold drinks","Thums Up","photo-1544145945-f90425340c7e"),
("pf001","Jean Paul Gaultier Le Male Elixir 75ml",79.99,"perfumes","Jean Paul Gaultier","photo-1594035910387-fea47794261f"),
("pf002","Davidoff Cool Water EDT 75ml",29.99,"perfumes","Davidoff","photo-1541643600914-78b084683601"),
("pf003","Jaguar Classic Black EDT 100ml",19.99,"perfumes","Jaguar","photo-1592945403244-b3fbafd7f539"),
("pf004","Skinn by Titan Raw EDP 100ml",24.99,"perfumes","Titan","photo-1595425970377-c9703cf48b6d"),
("el001","Logitech Wireless Mouse",12.99,"electronics","Logitech","photo-1527814050087-3793815479db"),
("el002","boAt Wireless Headphones",24.99,"electronics","boAt","photo-1505740420928-5e560c06d30e"),
("el003","JBL Portable Speaker",29.99,"electronics","JBL","photo-1608043152269-423dbba4e7e1"),
]
for pid,name,price,category,brand,img in extras:
    add(pid,name,price,category,brand,U+img,tier=2 if brand in {"PUMA","Nike","Adidas","Levi's","Crocs"} else 1,stock=35,rating=4.2,reviews=145,description=f"{name} by {brand}. An everyday essential, delivered fresh to your door.")


# ---------------------------------------------------------------------------
# More packaged food & drinks. (pid, name, USD price, category, brand, kind, flavour colour, weight/size note)
# Every item gets its own picture, drawn from its own name/brand/flavour colour.
# ---------------------------------------------------------------------------
FOOD_ITEMS = [
# biscuits & cookies
("bi001","Parle-G Gold Biscuits 800g",0.99,"biscuits","Parle","biscuit","#f2a900"),
("bi002","Britannia Good Day Cashew Cookies",0.59,"biscuits","Britannia","biscuit","#c62828"),
("bi003","Britannia Marie Gold Biscuits",0.49,"biscuits","Britannia","biscuit","#e65100"),
("bi004","Britannia Bourbon Cream Biscuits",0.59,"biscuits","Britannia","biscuit","#5d3a1a"),
("bi005","Oreo Vanilla Creme Biscuits",0.69,"biscuits","Oreo","biscuit","#1c3f94"),
("bi006","Sunfeast Dark Fantasy Choco Fills",1.49,"biscuits","Sunfeast","biscuit","#3e2723"),
("bi007","Parle Hide & Seek Chocolate Chip Cookies",0.89,"biscuits","Parle","biscuit","#6d4c41"),
("bi008","Parle Monaco Classic Salted Biscuits",0.39,"biscuits","Parle","biscuit","#fbc02d"),
("bi009","Britannia 50-50 Maska Chaska",0.35,"biscuits","Britannia","biscuit","#00897b"),
("bi010","Parle Krackjack Sweet & Salty Biscuits",0.35,"biscuits","Parle","biscuit","#43a047"),
("bi011","Britannia Jim Jam Cream Biscuits",0.55,"biscuits","Britannia","biscuit","#ad1457"),
("bi012","Unibic Choco Chip Cookies",1.69,"biscuits","Unibic","biscuit","#6a1b9a"),
# chocolates
("ch001","Cadbury Dairy Milk Silk Chocolate",1.29,"chocolates","Cadbury","chocolate","#4b1d7a"),
("ch002","Cadbury 5 Star Chocolate Bar",0.29,"chocolates","Cadbury","chocolate","#d32f2f"),
("ch003","Nestlé KitKat 4 Finger Wafer",0.59,"chocolates","Nestlé","chocolate","#c8102e"),
("ch004","Nestlé Munch Crunchy Wafer Bar",0.15,"chocolates","Nestlé","chocolate","#e53935"),
("ch005","Nestlé Milkybar Milk Chocolate",0.59,"chocolates","Nestlé","chocolate","#1e88e5"),
("ch006","Snickers Peanut Chocolate Bar",0.69,"chocolates","Snickers","chocolate","#7a3b1e"),
("ch007","Cadbury Perk Chocolate Wafer",0.15,"chocolates","Cadbury","chocolate","#00838f"),
("ch008","Cadbury Gems Chocolate Pouch",0.55,"chocolates","Cadbury","chocolate","#8e24aa"),
("ch009","Amul Dark Chocolate 150g",1.99,"chocolates","Amul","chocolate","#37474f"),
("ch010","Cadbury Bournville Rich Cocoa Dark",1.49,"chocolates","Bournville","chocolate","#3b1d5e"),
# snacks & namkeen
("sn004","Pringles Original Chips Tube",1.99,"snacks","Pringles","tube","#d8232a"),
("sn005","Pringles Sour Cream & Onion Tube",1.99,"snacks","Pringles","tube","#2e7d32"),
("sn006","Doritos Nacho Cheese Chips",0.59,"snacks","Doritos","chips","#d62828"),
("sn007","Uncle Chips Spicy Treat",0.59,"snacks","Uncle Chips","chips","#2e4aa0"),
("sn008","Haldiram's Aloo Bhujia 400g",2.49,"snacks","Haldiram's","chips","#c8102e"),
("sn009","Haldiram's Moong Dal Namkeen 200g",1.29,"snacks","Haldiram's","chips","#ef6c00"),
("sn010","Act II Instant Popcorn Butter",0.59,"snacks","Act II","chips","#e53935"),
("sn011","Too Yumm Multigrain Chips",0.59,"snacks","Too Yumm","chips","#2e7d32"),
("sn012","Lay's Magic Masala Chips",0.59,"snacks","Lay's","chips","#2e7d32"),
("sn013","Lay's American Style Cream & Onion",0.59,"snacks","Lay's","chips","#1565c0"),
("sn014","Kurkure Green Chutney Rajasthani Style",0.59,"snacks","Kurkure","chips","#2e7d32"),
("sn015","Bingo! Tedhe Medhe Masala Tadka",0.59,"snacks","Bingo!","chips","#f9a825"),
# instant food, sauces, breakfast
("if001","Sunfeast Yippee Magic Masala Noodles",0.39,"instant food","Sunfeast","noodles","#f6a800"),
("if002","Top Ramen Curry Noodles",0.39,"instant food","Top Ramen","noodles","#d62828"),
("if003","Maggi Veg Atta Noodles 4-Pack",1.49,"instant food","Maggi","noodles","#2e7d32"),
("if004","Sunfeast Pasta Treat Cheesy Macaroni",0.79,"instant food","Sunfeast","pasta","#f9a825"),
("if005","Knorr Classic Tomato Soup",0.65,"instant food","Knorr","salt","#d62828"),
("if006","Maggi Hot & Sweet Tomato Chilli Sauce",1.19,"instant food","Maggi","sauce","#e2231a"),
("if007","Kissan Fresh Tomato Ketchup 950g",1.99,"instant food","Kissan","sauce","#c62828"),
("if008","Kissan Mixed Fruit Jam 500g",1.99,"breakfast","Kissan","jar","#b71c1c"),
("if009","Sundrop Peanut Butter Crunchy 340g",2.69,"breakfast","Sundrop","jar","#c68a2d"),
("if010","Kellogg's Corn Flakes 475g",2.49,"breakfast","Kellogg's","cereal","#e2231a"),
("if011","Kellogg's Chocos 375g",2.99,"breakfast","Kellogg's","cereal","#5d3a1a"),
("if012","Quaker Oats 1kg",2.99,"breakfast","Quaker","cereal","#c8102e"),
("if013","Saffola Masala Oats Classic Masala",0.55,"breakfast","Saffola","cereal","#ef6c00"),
# cooking staples & spices
("ck001","Fortune Sunlite Refined Sunflower Oil 1L",1.99,"cooking","Fortune","oil","#f39200"),
("ck002","Saffola Gold Edible Oil 1L",2.49,"cooking","Saffola","oil","#c8102e"),
("ck003","Amul Pure Ghee 1L",7.29,"cooking","Amul","tin","#0a5da8"),
("ck004","Madhur Pure Sugar 1kg",0.59,"cooking","Madhur","sugar","#1565c0"),
("ck005","Tata Sampann Besan 500g",1.09,"cooking","Tata Sampann","dal","#f9a825"),
("ck006","Tata Sampann Rajma Chitra 500g",1.19,"cooking","Tata Sampann","dal","#8d2f2f"),
("ck007","Tata Sampann Toor Dal 1kg",2.39,"cooking","Tata Sampann","dal","#2e7d32"),
("ck008","Aashirvaad Multigrain Atta 5kg",4.49,"cooking","Aashirvaad","atta","#6d4c1d"),
("ck009","Daawat Rozana Basmati Rice 5kg",5.99,"cooking","Daawat","rice","#c2185b"),
("ck010","MDH Chana Masala 100g",0.69,"spices","MDH","spice","#c8102e"),
("ck011","Everest Garam Masala 100g",1.19,"spices","Everest","spice","#8e1b1b"),
("ck012","Everest Turmeric Powder 200g",0.79,"spices","Everest","spice","#f9a825"),
("ck013","MDH Deggi Mirch 100g",1.19,"spices","MDH","spice","#d62828"),
# cold drinks, juices, energy
("dr004","Pepsi 750ml",1.29,"cold drinks","Pepsi","drink","#0b3d91"),
("dr005","Fanta Orange 750ml",1.29,"cold drinks","Fanta","drink","#f57c00"),
("dr006","Limca Lemon Lime 750ml",1.29,"cold drinks","Limca","drink","#7cb342"),
("dr007","Mountain Dew 750ml",1.29,"cold drinks","Mountain Dew","drink","#9ccc65"),
("dr008","Coca-Cola Can 300ml",0.69,"cold drinks","Coca-Cola","can","#e61a27"),
("dr009","Red Bull Energy Drink 250ml",1.89,"cold drinks","Red Bull","can","#1f3b73"),
("ju001","Frooti Mango Drink 1L",1.19,"juices","Frooti","juice","#f9a825"),
("ju002","Maaza Mango Drink 1.2L",1.39,"juices","Maaza","juice","#e65100"),
("ju003","Real Fruit Power Mixed Fruit 1L",1.89,"juices","Real","juice","#d84315"),
("ju004","Real Fruit Power Guava 1L",1.89,"juices","Real","juice","#7cb342"),
# tea, coffee, health drinks
("tc001","Nescafé Classic Instant Coffee 100g",3.99,"tea & coffee","Nescafé","jar","#8b1a1a"),
("tc002","Bru Instant Coffee 100g",3.49,"tea & coffee","Bru","jar","#5d3a1a"),
("tc003","Brooke Bond Red Label Tea 500g",3.99,"tea & coffee","Brooke Bond","tea","#c8102e"),
("tc004","Brooke Bond Taj Mahal Tea 250g",3.49,"tea & coffee","Brooke Bond","tea","#6a1b1b"),
("tc005","Tetley Green Tea Lemon & Honey 25 Bags",2.99,"tea & coffee","Tetley","tea","#2e7d32"),
("hd001","Horlicks Classic Malt 500g",3.49,"health drinks","Horlicks","tin","#1565c0"),
("hd002","Bournvita Chocolate Health Drink 500g",3.49,"health drinks","Bournvita","tin","#7b1e1e"),
("hd003","Complan Royale Chocolate 500g",5.49,"health drinks","Complan","tin","#d62828"),
("hd004","Boost Malted Health Drink 500g",3.29,"health drinks","Boost","tin","#0b3d91"),
]
FOOD_KIND = {}
FOOD_COLOR = {}
for _pid,_name,_price,_cat,_brand,_kind,_hex in FOOD_ITEMS:
    add(_pid,_name,_price,_cat,_brand,"",tier=1,stock=40,rating=round(4.0+(sum(map(ord,_pid))%9)*0.1,1),
        reviews=60+(sum(map(ord,_pid))*7)%420,
        description=f"{_name} by {_brand}. Fresh stock, sealed pack, delivered to your door.")
    FOOD_KIND[_pid]=_kind
    FOOD_COLOR[_pid]=_hex

# Compatibility aliases for the original project's known product IDs.
# These products are still available so older cart/AI demo flows do not break.
add("p200", "Logitech MX Master Wireless Mouse", 12.99, "electronics", "Logitech", U+"photo-1527814050087-3793815479db", tier=1)
add("p201", "Logitech Lift Vertical Mouse", 18.99, "electronics", "Logitech", U+"photo-1527814050087-3793815479db", tier=1)
add("p202", "Logitech G502 Gaming Mouse", 29.99, "electronics", "Logitech", U+"photo-1527814050087-3793815479db", tier=2)
add("p999", "Limited Edition Watch", 59.99, "special", "Generic", U+"photo-1523275335684-37898b6baf30", tier=2, stock=0)



# ---------------------------------------------------------------------------
# Product type ("kind") + picture.
#
# The old build picked photos from a shared pool by *position*, so e.g. the
# 9th grocery item could receive the photo of rice while being Maggi. Now every
# picture is generated from the product itself (see product_art.py), so name,
# brand, colour and picture always agree.
# ---------------------------------------------------------------------------
def _kind_of(p: Product) -> str:
    if p.product_id in FOOD_KIND: return FOOD_KIND[p.product_id]
    n, c = p.name.lower(), p.category
    if c == "shoes": return "sneaker"
    if c == "crocs-slippers": return "clog"
    if c == "slippers": return "slide"
    if c == "shirts": return "polo" if "polo" in n else ("tee" if "t-shirt" in n else "shirt")
    if c == "jeans": return "jeans" if "jeans" in n else "pants"
    if c == "hoodies": return "zip hoodie" if "zip" in n else "hoodie"
    if c == "jackets": return "denim jacket" if ("denim" in n or "trucker" in n) else "jacket"
    if c == "shorts": return "shorts"
    if c == "bags": return "backpack"
    if c == "hair care": return "hair oil"
    if c == "snacks": return "chips"
    if c == "cold drinks": return "drink"
    if c == "perfumes": return "perfume"
    if c == "grocery":
        for key, kind in (("rice", "rice"), ("atta", "atta"), ("dal", "dal"), ("milk", "milk"),
                          ("salt", "salt"), ("noodle", "noodles"), ("tea", "tea")):
            if key in n: return kind
        return "rice"
    if c == "electronics":
        if "mouse" in n: return "mouse"
        if "headphone" in n: return "headphones"
        if "speaker" in n: return "speaker"
    if "watch" in n: return "watch"
    return "rice"

from pathlib import Path as _Path
_PHOTO_DIR = _Path(__file__).resolve().parents[2] / "frontend" / "static" / "products"

def _image_for(pid: str) -> str:
    # Real photo (downloaded by backend/download_images.py) if present, else generated picture.
    for ext in ("jpg", "jpeg", "png", "webp"):
        if (_PHOTO_DIR / f"{pid}.{ext}").exists():
            return f"/static/products/{pid}.{ext}"
    return f"/product-image/{pid}.svg?v=3"

for _pid, _p in list(PRODUCTS.items()):
    PRODUCTS[_pid] = Product(
        _p.product_id, _p.name, _p.price_usd, _p.category, _p.brand_tier,
        _image_for(_p.product_id),
        _p.in_stock, _p.available_quantity, _p.brand, _p.fit, _p.sizes, _p.color,
        _p.rating, _p.review_count, _p.description, _kind_of(_p),
    )

CATEGORY_LABELS = {
    "shoes": "Shoes", "crocs-slippers": "Crocs & Clogs", "slippers": "Slides & Sandals",
    "shirts": "Shirts & T-shirts", "jeans": "Jeans & Trousers", "hoodies": "Hoodies",
    "jackets": "Jackets", "shorts": "Shorts", "grocery": "Grocery", "hair care": "Hair Care",
    "bags": "Bags", "snacks": "Snacks", "cold drinks": "Cold Drinks", "perfumes": "Perfumes",
    "electronics": "Electronics", "special": "Special",
    "biscuits": "Biscuits & Cookies", "chocolates": "Chocolates", "instant food": "Instant Food & Sauces",
    "breakfast": "Breakfast & Spreads", "cooking": "Cooking Staples", "spices": "Spices & Masala",
    "juices": "Juices", "tea & coffee": "Tea & Coffee", "health drinks": "Health Drinks",
}

def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category.title())

def get_product(product_id: str):
    return PRODUCTS.get(base_product_id(product_id))

def list_products():
    return list(PRODUCTS.values())

def product_image_svg(product_id: str) -> str | None:
    from app.product_art import render_svg
    p = get_product(product_id)
    if not p:
        return None
    return render_svg(name=p.name, brand=p.brand, kind=p.kind, color_text=FOOD_COLOR.get(p.product_id, p.color), category=p.category)


# ---------------------------------------------------------------------------
# Seller (shopkeeper) managed changes: price, stock, pictures, hidden products, new products.
# Saved in backend/data/products.json (+ backend/data/uploads/) and applied again at every start.
# ---------------------------------------------------------------------------
import base64 as _b64
import json as _json
import os as _os
import re as _re
import secrets as _secrets
import threading as _threading
from dataclasses import replace as _replace

_DATA_DIR = _Path(_os.getenv("DATA_DIR") or _Path(__file__).resolve().parents[2] / "data")
_UPLOADS = _DATA_DIR / "uploads"
_LOCK = _threading.RLock()
_HIDDEN: dict[str, Product] = {}       # products the seller switched off (not shown in the shop)
_STATE: dict = {"overrides": {}, "hidden": [], "custom": []}
MAX_IMAGE_BYTES = 2_500_000

CATEGORY_KIND = {
    "biscuits": "biscuit", "chocolates": "chocolate", "breakfast": "cereal", "cooking": "oil",
    "spices": "spice", "juices": "juice", "tea & coffee": "jar", "health drinks": "tin",
    "instant food": "noodles",
}
SIZE_PRESETS = {"none": (), "clothing": CLOTHING_SIZES, "shoes": SHOE_SIZES}


def _load_state() -> None:
    try:
        raw = _json.loads((_DATA_DIR / "products.json").read_text(encoding="utf-8"))
        for k in ("overrides", "hidden", "custom"):
            _STATE[k] = raw.get(k, _STATE[k])
    except Exception:
        pass


def _save_state() -> None:
    try:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _DATA_DIR / "products.json.tmp"
        tmp.write_text(_json.dumps(_STATE, indent=2), encoding="utf-8")
        tmp.replace(_DATA_DIR / "products.json")
    except Exception:
        pass  # best effort: the app keeps working from memory


# ---- uploaded pictures ----
_DATA_URL = _re.compile(r"^data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$")
_UPLOAD_NAME = _re.compile(r"^[A-Za-z0-9_-]+\.(jpg|png|webp)$")


def _image_ext(raw: bytes) -> str | None:
    if raw[:3] == b"\xff\xd8\xff":
        return "jpg"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return None


def save_image(pid: str, data_url: str) -> str:
    """Save a picture sent as a data URL (JPEG, PNG or WebP, up to 2.5 MB). Returns the file name."""
    m = _DATA_URL.match(str(data_url or "").strip())
    if not m:
        raise ValueError("Upload a JPEG, PNG or WebP picture")
    try:
        raw = _b64.b64decode(m.group(2), validate=False)
    except Exception:
        raise ValueError("The picture could not be read")
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Picture is too big (maximum 2.5 MB)")
    ext = _image_ext(raw)
    if ext is None:
        raise ValueError("Upload a real JPEG, PNG or WebP picture")
    with _LOCK:
        _UPLOADS.mkdir(parents=True, exist_ok=True)
        for old in _UPLOADS.glob(pid + ".*"):
            old.unlink(missing_ok=True)
        (_UPLOADS / f"{pid}.{ext}").write_bytes(raw)
    return f"{pid}.{ext}"


def upload_path(name: str):
    """Path of an uploaded picture, or None if the name is not valid / the file is missing."""
    if not _UPLOAD_NAME.match(name or ""):
        return None
    p = _UPLOADS / name
    return p if p.is_file() else None


def _upload_url(fn: str) -> str:
    p = _UPLOADS / fn
    try:
        v = int(p.stat().st_mtime)
    except OSError:
        v = 0
    return f"/uploads/{fn}?v={v}"


# ---- build products from saved data ----
def _clean_sizes(sizes) -> tuple[str, ...]:
    out: list[str] = []
    for s_ in sizes or ():
        s_ = str(s_).strip()
        if s_ and len(s_) <= 8 and s_ not in out:
            out.append(s_)
    if len(out) > 12:
        raise ValueError("Use at most 12 sizes")
    return tuple(out)


def _make_custom(c: dict) -> Product:
    p = Product(
        product_id=c["id"], name=c["name"], price_usd=float(c["price_inr"]) / USD_TO_INR, category=c["category"],
        brand_tier=2, image_url=_image_for(c["id"]), in_stock=True, available_quantity=int(c.get("stock", 0)),
        brand=c.get("brand") or "Unbranded", sizes=tuple(c.get("sizes") or ()), color=c.get("color", ""),
        description=c.get("description") or "Added by the seller.", rating=4.0, review_count=0,
    )
    return _replace(p, kind=CATEGORY_KIND.get(p.category) or _kind_of(p))


def _apply_override(p: Product, o: dict) -> Product:
    if "price_inr" in o:
        p = _replace(p, price_usd=float(o["price_inr"]) / USD_TO_INR)
    if "stock" in o:
        p = _replace(p, available_quantity=int(o["stock"]), in_stock=int(o["stock"]) > 0)
    for key in ("name", "brand", "description"):
        if key in o:
            p = _replace(p, **{key: str(o[key])})
    if o.get("image") and (_UPLOADS / o["image"]).is_file():
        p = _replace(p, image_url=_upload_url(o["image"]))
    return p


def _apply_state() -> None:
    for c in _STATE["custom"]:
        PRODUCTS[c["id"]] = _make_custom(c)
    for pid, o in _STATE["overrides"].items():
        if pid in PRODUCTS:
            PRODUCTS[pid] = _apply_override(PRODUCTS[pid], o)
    for pid in _STATE["hidden"]:
        p = PRODUCTS.pop(pid, None)
        if p:
            _HIDDEN[pid] = p


_load_state()
_apply_state()


# ---- public functions used by the seller dashboard ----
def all_managed_products() -> list[tuple[Product, bool]]:
    """Every product with its 'shown in shop' flag."""
    with _LOCK:
        return [(p, True) for p in PRODUCTS.values()] + [(p, False) for p in _HIDDEN.values()]


def is_custom(pid: str) -> bool:
    return any(c["id"] == pid for c in _STATE["custom"])


def _check_price(price_inr) -> float:
    price_inr = round(float(price_inr), 2)
    if not (0 < price_inr <= 1_000_000):
        raise ValueError("Price must be between 0.01 and 10,00,000")
    return price_inr


def _check_stock(stock) -> int:
    if int(stock) != float(stock) or not (0 <= int(stock) <= 100_000):
        raise ValueError("Stock must be a whole number from 0 to 100000")
    return int(stock)


def update_product(pid: str, *, price_inr=None, stock=None, active=None, name=None, brand=None,
                   description=None, image=None) -> Product:
    """Change price (rupees), stock, visibility, name, brand, description or picture."""
    with _LOCK:
        p = PRODUCTS.get(pid) or _HIDDEN.get(pid)
        if p is None:
            raise KeyError(pid)
        new_ov: dict = {}
        if price_inr is not None:
            new_ov["price_inr"] = _check_price(price_inr)
        if stock is not None:
            new_ov["stock"] = _check_stock(stock)
        if name is not None:
            name = str(name).strip()
            if not name or len(name) > 80:
                raise ValueError("Enter a product name (up to 80 letters)")
            new_ov["name"] = name
        if brand is not None:
            brand = str(brand).strip()
            if len(brand) > 40:
                raise ValueError("Brand can have up to 40 letters")
            new_ov["brand"] = brand or "Unbranded"
        if description is not None:
            new_ov["description"] = str(description).strip()[:300]
        if image:
            new_ov["image"] = save_image(pid, image)       # raises ValueError for a bad picture
        ov = _STATE["overrides"].setdefault(pid, {})
        ov.update(new_ov)
        p = _apply_override(p, ov)
        if active is not None:
            if active:
                _HIDDEN.pop(pid, None)
                PRODUCTS[pid] = p
                if pid in _STATE["hidden"]:
                    _STATE["hidden"].remove(pid)
            else:
                PRODUCTS.pop(pid, None)
                _HIDDEN[pid] = p
                if pid not in _STATE["hidden"]:
                    _STATE["hidden"].append(pid)
        elif pid in PRODUCTS:
            PRODUCTS[pid] = p
        else:
            _HIDDEN[pid] = p
        _save_state()
        return p


def add_product(name: str, brand: str, category: str, price_inr, stock, description: str = "",
                color: str = "", sizes=(), image: str | None = None) -> Product:
    name, brand = str(name).strip(), str(brand).strip()
    category = str(category).strip().lower()
    if not name or len(name) > 80:
        raise ValueError("Enter a product name (up to 80 letters)")
    if len(brand) > 40:
        raise ValueError("Brand can have up to 40 letters")
    if not category or len(category) > 30:
        raise ValueError("Choose or type a category")
    price_inr, stock = _check_price(price_inr), _check_stock(stock)
    sizes = _clean_sizes(sizes)
    with _LOCK:
        pid = "sk" + _secrets.token_hex(3)
        fn = save_image(pid, image) if image else None      # check the picture before anything is stored
        c = {"id": pid, "name": name, "brand": brand, "category": category, "price_inr": price_inr,
             "stock": stock, "description": str(description).strip()[:300], "color": str(color).strip()[:30],
             "sizes": list(sizes)}
        _STATE["custom"].append(c)
        if fn:
            _STATE["overrides"].setdefault(pid, {})["image"] = fn
        PRODUCTS[pid] = _apply_override(_make_custom(c), _STATE["overrides"].get(pid, {}))
        _save_state()
        return PRODUCTS[pid]


def delete_custom_product(pid: str) -> None:
    with _LOCK:
        if not is_custom(pid):
            raise ValueError("Only products you added can be deleted; switch other products off instead")
        PRODUCTS.pop(pid, None)
        _HIDDEN.pop(pid, None)
        _STATE["custom"] = [c for c in _STATE["custom"] if c["id"] != pid]
        _STATE["overrides"].pop(pid, None)
        if pid in _STATE["hidden"]:
            _STATE["hidden"].remove(pid)
        for old in _UPLOADS.glob(pid + ".*"):
            old.unlink(missing_ok=True)
        _save_state()


def adjust_stock(pid: str, delta: int) -> None:
    """Used when an order is placed (negative) or cancelled (positive)."""
    with _LOCK:
        p = PRODUCTS.get(pid) or _HIDDEN.get(pid)
        if p is not None:
            update_product(pid, stock=max(0, p.available_quantity + int(delta)))
