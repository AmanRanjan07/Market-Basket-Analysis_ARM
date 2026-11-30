#!/usr/bin/env python3
"""
Generates BasketIQ's 10-category, 180-product Indian supermarket catalogue JSON
(backend/src/main/resources/catalogue/basketiq_catalogue_v1.json),
local 400x400 product & category SVG illustrations (frontend/public/images/...),
and the asset manifest (data/manifests/product_asset_manifest.json).
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE_OUT = ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
PROD_IMG_DIR = ROOT / "frontend" / "public" / "images" / "products"
CAT_IMG_DIR = ROOT / "frontend" / "public" / "images" / "categories"
MANIFEST_OUT = ROOT / "data" / "manifests" / "product_asset_manifest.json"

CATEGORIES = [
    {
        "slug": "staples-essentials",
        "name": "Staples & Essentials",
        "description": "Basmati & Sona Masoori rice, whole wheat atta, dals, pulses, sugar, salt, and daily pantry grains.",
        "icon": "Wheat",
        "displayOrder": 1,
        "palette": ("#F5EFE6", "#1F5E4B", "#D97706"),
        "shape": "pouch",
    },
    {
        "slug": "snacks-packaged-foods",
        "name": "Snacks & Packaged Foods",
        "description": "Chips, biscuits, cookies, namkeen, bhujia, roasted makhana, crackers, and chocolates.",
        "icon": "Cookie",
        "displayOrder": 2,
        "palette": ("#FEF3C7", "#92400E", "#F59E0B"),
        "shape": "bag",
    },
    {
        "slug": "dairy-breakfast",
        "name": "Dairy & Breakfast",
        "description": "Milk, butter, cheese, paneer, curd, yogurt, buttermilk, cream, and farm eggs.",
        "icon": "Milk",
        "displayOrder": 3,
        "palette": ("#EFF6FF", "#1E40AF", "#3B82F6"),
        "shape": "carton",
    },
    {
        "slug": "beverages",
        "name": "Beverages",
        "description": "Assam & Darjeeling teas, instant & filter coffee, fruit juices, coconut water, and refreshing drinks.",
        "icon": "Coffee",
        "displayOrder": 4,
        "palette": ("#ECFDF5", "#065F46", "#10B981"),
        "shape": "bottle",
    },
    {
        "slug": "cooking-oils-spices",
        "name": "Cooking Oils & Spices",
        "description": "Cold-pressed & refined oils, pure desi ghee, ground spices, masalas, ketchup, and sauces.",
        "icon": "Flame",
        "displayOrder": 5,
        "palette": ("#FFF7ED", "#9A3412", "#EA580C"),
        "shape": "jar",
    },
    {
        "slug": "instant-ready-to-cook",
        "name": "Instant & Ready-to-Cook Foods",
        "description": "Instant noodles, Italian pasta, vermicelli, dosa/idli mixes, soups, and ready-to-eat meals.",
        "icon": "Utensils",
        "displayOrder": 6,
        "palette": ("#FEF2F2", "#991B1B", "#EF4444"),
        "shape": "box",
    },
    {
        "slug": "household-essentials",
        "name": "Household Essentials",
        "description": "Laundry detergents, dishwashing liquids, surface cleaners, paper tissues, and kitchen wraps.",
        "icon": "Sparkles",
        "displayOrder": 7,
        "palette": ("#F0FDFA", "#115E59", "#14B8A6"),
        "shape": "bottle",
    },
    {
        "slug": "personal-care",
        "name": "Personal Care",
        "description": "Oral care, shampoos, bath soaps, handwash, hair oils, moisturizers, and grooming essentials.",
        "icon": "Heart",
        "displayOrder": 8,
        "palette": ("#FDF2F8", "#831843", "#EC4899"),
        "shape": "tube",
    },
    {
        "slug": "bakery-cereals",
        "name": "Bakery & Cereals",
        "description": "Sandwich breads, pav buns, rusks, cornflakes, oats, muesli, jams, honey, and peanut butter.",
        "icon": "Croissant",
        "displayOrder": 9,
        "palette": ("#FAF5FF", "#5B21B6", "#8B5CF6"),
        "shape": "box",
    },
    {
        "slug": "fresh-produce",
        "name": "Fresh Produce",
        "description": "Supporting fresh produce selection (apples, bananas, tomatoes, potatoes, onions).",
        "icon": "Apple",
        "displayOrder": 10,
        "palette": ("#F0FDF4", "#166534", "#22C55E"),
        "shape": "produce",
    },
]

# Tuple format: (category_slug, subcategory, name, brand, qty, unit, price, cost_price, stock, dietary_tags, desc)
PRODUCTS_SPEC = [
    # --- 1. Staples & Essentials (25) ---
    ("staples-essentials", "Rice", "Premium Aged Basmati Rice", "Deccan Harvest", 1, "kg", 149.00, 122.00, 140, "VEGETARIAN,GLUTEN_FREE", "Extra-long aromatic aged basmati grains ideal for biryani and pulao."),
    ("staples-essentials", "Rice", "Royal Basmati Rice Family Pack", "Deccan Harvest", 5, "kg", 699.00, 585.00, 75, "VEGETARIAN,GLUTEN_FREE", "5 kg bulk family pack of fluffy aged basmati rice."),
    ("staples-essentials", "Rice", "Daily Sona Masoori Rice", "Deccan Harvest", 5, "kg", 315.00, 265.00, 110, "VEGETARIAN,GLUTEN_FREE", "Lightweight, low-starch South Indian Sona Masoori rice for daily meals."),
    ("staples-essentials", "Rice", "Brown Basmati Wholegrain Rice", "BasketIQ Select", 1, "kg", 165.00, 134.00, 65, "VEGETARIAN,GLUTEN_FREE", "Unpolished wholegrain brown basmati rice rich in natural bran fiber."),
    ("staples-essentials", "Flours", "Whole Wheat Chakki Atta", "BasketIQ Pantry", 5, "kg", 249.00, 212.00, 150, "VEGETARIAN", "100% MP Sharbati whole wheat stone-ground chakki atta for soft rotis."),
    ("staples-essentials", "Flours", "Whole Wheat Chakki Atta Value Pack", "BasketIQ Pantry", 10, "kg", 475.00, 410.00, 80, "VEGETARIAN", "10 kg household value bag of fresh stone-ground whole wheat flour."),
    ("staples-essentials", "Flours", "Multigrain Protein Rich Atta", "BasketIQ Select", 5, "kg", 329.00, 272.00, 90, "VEGETARIAN", "Balanced blend of wheat, oats, ragi, chana, and soya flours."),
    ("staples-essentials", "Flours", "Fine Chana Besan Flour", "BasketIQ Pantry", 1, "kg", 112.00, 90.00, 115, "VEGETARIAN,GLUTEN_FREE", "100% pure Bengal gram besan for pakoras, chillas, and sweets."),
    ("staples-essentials", "Flours", "Refined All-Purpose Maida", "BasketIQ Pantry", 1, "kg", 54.00, 43.00, 130, "VEGETARIAN", "Fine white baking and culinary maida flour."),
    ("staples-essentials", "Flours", "Bombay Rava Sooji", "BasketIQ Pantry", 1, "kg", 64.00, 51.00, 125, "VEGETARIAN", "Coarse semolina sooji ideal for upma, halwa, and rava idli."),
    ("staples-essentials", "Pulses & Dals", "Unpolished Toor Dal (Arhar)", "Deccan Harvest", 1, "kg", 159.00, 134.00, 160, "VEGETARIAN,GLUTEN_FREE", "Protein-rich unpolished yellow pigeon peas for sambar and dal tadka."),
    ("staples-essentials", "Pulses & Dals", "Yellow Split Moong Dal", "Deccan Harvest", 1, "kg", 142.00, 118.00, 140, "VEGETARIAN,GLUTEN_FREE", "Light, easy-to-digest split yellow moong dal."),
    ("staples-essentials", "Pulses & Dals", "Red Masoor Dal Split", "Deccan Harvest", 1, "kg", 124.00, 102.00, 120, "VEGETARIAN,GLUTEN_FREE", "Quick-cooking split red lentils for everyday curries and soups."),
    ("staples-essentials", "Pulses & Dals", "Chana Dal Bengal Gram", "Deccan Harvest", 1, "kg", 108.00, 88.00, 130, "VEGETARIAN,GLUTEN_FREE", "Split chickpeas with mild nutty flavour for tadka and snacks."),
    ("staples-essentials", "Pulses & Dals", "White Split Urad Dal Gota", "Deccan Harvest", 1, "kg", 168.00, 139.00, 95, "VEGETARIAN,GLUTEN_FREE", "Whole and split white urad dal suited for crisp idli and dosa batter."),
    ("staples-essentials", "Pulses & Dals", "Kabuli Chana White Chickpeas", "Deccan Harvest", 1, "kg", 155.00, 128.00, 105, "VEGETARIAN,GLUTEN_FREE", "Bold-size Kabuli chickpeas for chole masala and salads."),
    ("staples-essentials", "Pulses & Dals", "Kashmiri Red Rajma Beans", "Deccan Harvest", 1, "kg", 164.00, 136.00, 100, "VEGETARIAN,GLUTEN_FREE", "Creamy red kidney beans for classic North Indian rajma chawal."),
    ("staples-essentials", "Sweeteners", "Refined White Cane Sugar", "BasketIQ Pantry", 1, "kg", 52.00, 44.00, 200, "VEGETARIAN,GLUTEN_FREE", "Fine crystalline sulphur-free refined cane sugar."),
    ("staples-essentials", "Sweeteners", "Natural Unrefined Jaggery Powder", "Deccan Harvest", 500, "g", 68.00, 52.00, 95, "VEGETARIAN,GLUTEN_FREE", "Chemical-free traditional sugarcane jaggery powder."),
    ("staples-essentials", "Salts", "Vacuum Evaporated Iodized Salt", "BasketIQ Pantry", 1, "kg", 28.00, 21.00, 250, "VEGETARIAN,GLUTEN_FREE", "Free-flowing pure iodized table and cooking salt."),
    ("staples-essentials", "Salts", "Himalayan Pink Rock Salt", "BasketIQ Select", 500, "g", 55.00, 40.00, 110, "VEGETARIAN,GLUTEN_FREE", "Natural mineral-rich Sendha Namak fine pink salt."),
    ("staples-essentials", "Breakfast Grains", "Thick Flattened Rice Poha", "BasketIQ Pantry", 1, "kg", 74.00, 58.00, 140, "VEGETARIAN,GLUTEN_FREE", "Clean, zero-dust thick poha flakes for kanda poha and chivda."),
    ("staples-essentials", "Breakfast Grains", "Pearl Tapioca Sabudana", "BasketIQ Pantry", 500, "g", 58.00, 45.00, 90, "VEGETARIAN,GLUTEN_FREE", "Medium-pearl sabudana for non-sticky khichdi and vada."),
    ("staples-essentials", "Breakfast Grains", "Roasted Wheat Dalia", "BasketIQ Pantry", 500, "g", 54.00, 42.00, 85, "VEGETARIAN", "Cracked whole wheat porridge grain for wholesome savoury meals."),
    ("staples-essentials", "Flours", "Millet Ragi Finger Flour", "BasketIQ Select", 500, "g", 62.00, 48.00, 80, "VEGETARIAN,GLUTEN_FREE", "Calcium-rich stone-milled finger millet flour."),

    # --- 2. Snacks & Packaged Foods (25) ---
    ("snacks-packaged-foods", "Chips", "Classic Salted Potato Chips", "CrunchCraft", 50, "g", 20.00, 14.00, 220, "VEGETARIAN,GLUTEN_FREE", "Thin crispy golden potato chips lightly seasoned with sea salt."),
    ("snacks-packaged-foods", "Chips", "Indian Masala Potato Chips", "CrunchCraft", 50, "g", 20.00, 14.00, 210, "VEGETARIAN,GLUTEN_FREE", "Zesty spiced potato chips tossed with tangy Indian masala."),
    ("snacks-packaged-foods", "Chips", "Kerala Coconut Oil Banana Chips", "CrunchCraft", 150, "g", 75.00, 54.00, 120, "VEGETARIAN,GLUTEN_FREE", "Authentic Nendran banana crisps fried in pure coconut oil."),
    ("snacks-packaged-foods", "Chips", "Baked Multigrain Sea Salt Chips", "BasketIQ Select", 60, "g", 35.00, 25.00, 100, "VEGETARIAN", "Oven-baked corn, wheat, and oats crisps with 40% less oil."),
    ("snacks-packaged-foods", "Biscuits", "Crispy Salted Tea Crackers", "OvenBaked", 200, "g", 35.00, 26.00, 160, "VEGETARIAN", "Flaky oven-baked salted crackers ideal for evening tea."),
    ("snacks-packaged-foods", "Biscuits", "Original Glucose Energy Biscuits", "OvenBaked", 250, "g", 25.00, 19.00, 240, "VEGETARIAN", "Classic crunchy glucose biscuits loved across Indian households."),
    ("snacks-packaged-foods", "Biscuits", "Bourbon Chocolate Cream Biscuits", "OvenBaked", 150, "g", 40.00, 29.00, 175, "VEGETARIAN", "Crisp cocoa biscuits layered with smooth chocolate cream."),
    ("snacks-packaged-foods", "Biscuits", "Vanilla Crème Sandwich Biscuits", "OvenBaked", 150, "g", 38.00, 27.50, 150, "VEGETARIAN", "Golden sandwich biscuits filled with creamy vanilla frosting."),
    ("snacks-packaged-foods", "Biscuits", "Light Classic Marie Biscuits", "OvenBaked", 250, "g", 36.00, 27.00, 180, "VEGETARIAN", "Low-fat crisp tea-time Marie biscuits."),
    ("snacks-packaged-foods", "Cookies", "Dark Chocolate Chip Cookies", "OvenBaked", 200, "g", 65.00, 47.00, 140, "VEGETARIAN", "Butter-baked cookies loaded with rich dark chocolate chips."),
    ("snacks-packaged-foods", "Cookies", "Roasted Cashew Butter Cookies", "OvenBaked", 150, "g", 55.00, 40.00, 130, "VEGETARIAN", "Melt-in-mouth bakery cookies studded with roasted cashew bits."),
    ("snacks-packaged-foods", "Biscuits", "High-Fiber Wheat Digestive Biscuits", "BasketIQ Select", 400, "g", 85.00, 64.00, 135, "VEGETARIAN", "Wholesome whole-wheat digestive biscuits for guilt-free snacking."),
    ("snacks-packaged-foods", "Namkeen", "Indori Ratlami Sev Namkeen", "HaldiSpice", 200, "g", 55.00, 40.00, 145, "VEGETARIAN,GLUTEN_FREE", "Spiced clove-and-pepper gram flour sev snack."),
    ("snacks-packaged-foods", "Namkeen", "Bikaneri Crispy Bhujia", "HaldiSpice", 400, "g", 98.00, 72.00, 150, "VEGETARIAN,GLUTEN_FREE", "Traditional moth-bean and besan crispy bhujia namkeen."),
    ("snacks-packaged-foods", "Namkeen", "Madras Spicy Mixture", "HaldiSpice", 200, "g", 58.00, 42.00, 130, "VEGETARIAN,GLUTEN_FREE", "Crunchy blend of boondi, sev, curry leaves, and roasted peanuts."),
    ("snacks-packaged-foods", "Namkeen", "Crispy Salted Moong Dal Snack", "HaldiSpice", 150, "g", 48.00, 35.00, 140, "VEGETARIAN,GLUTEN_FREE", "Golden fried split moong dal lightly dusted with salt."),
    ("snacks-packaged-foods", "Popcorn", "Classic Butter Salted Popcorn", "CrunchCraft", 90, "g", 45.00, 31.00, 115, "VEGETARIAN,GLUTEN_FREE", "Ready-to-eat airy golden buttered popcorn."),
    ("snacks-packaged-foods", "Crackers", "Herbed Olive Oil Crackers", "BasketIQ Select", 150, "g", 72.00, 52.00, 90, "VEGETARIAN", "Thin savoury baked crackers seasoned with oregano and rosemary."),
    ("snacks-packaged-foods", "Nuts & Seeds", "Roasted Salted Crunchy Peanuts", "HaldiSpice", 200, "g", 62.00, 45.00, 140, "VEGETARIAN,GLUTEN_FREE", "Dry-roasted skinless peanuts with light rock salt."),
    ("snacks-packaged-foods", "Healthy Snacks", "Himalayan Salt Roasted Makhana", "BasketIQ Select", 70, "g", 99.00, 68.00, 110, "VEGETARIAN,GLUTEN_FREE", "Slow-roasted fox nuts tossed in olive oil and pink salt."),
    ("snacks-packaged-foods", "Healthy Snacks", "Peri Peri Roasted Makhana", "BasketIQ Select", 70, "g", 105.00, 72.00, 95, "VEGETARIAN,GLUTEN_FREE", "Crunchy fox nuts coated in smoky peri-peri spice."),
    ("snacks-packaged-foods", "Chocolates", "Smooth Dairy Milk Chocolate Bar", "CocoaPeak", 50, "g", 45.00, 33.00, 200, "VEGETARIAN", "Creamy milk chocolate bar crafted for sweet cravings."),
    ("snacks-packaged-foods", "Chocolates", "70% Dark Roasted Almond Chocolate", "CocoaPeak", 90, "g", 125.00, 88.00, 110, "VEGETARIAN,GLUTEN_FREE", "Intense dark chocolate embedded with whole California almonds."),
    ("snacks-packaged-foods", "Traditional", "Methi Masala Crispy Khakhra", "HaldiSpice", 200, "g", 65.00, 47.00, 100, "VEGETARIAN", "Vacuum-packed Gujarati whole-wheat roasted fenugreek flatbreads."),
    ("snacks-packaged-foods", "Namkeen", "Spiced Chana Jor Garam", "HaldiSpice", 150, "g", 45.00, 32.00, 110, "VEGETARIAN,GLUTEN_FREE", "Flattened roasted black chickpeas with tangy chaat masala."),

    # --- 3. Dairy & Breakfast (20) ---
    ("dairy-breakfast", "Milk", "Pasteurised Toned Fresh Milk", "Sahyadri Dairy", 500, "ml", 28.00, 24.00, 220, "VEGETARIAN,GLUTEN_FREE", "Hygienically packed fresh toned milk (3% fat) for tea and daily use."),
    ("dairy-breakfast", "Milk", "Full Cream Gold Milk", "Sahyadri Dairy", 1, "L", 68.00, 58.00, 180, "VEGETARIAN,GLUTEN_FREE", "Rich full-cream milk (6% fat) ideal for curd, paneer, and desserts."),
    ("dairy-breakfast", "Milk", "UHT Tetra Pack Toned Milk", "Sahyadri Dairy", 1, "L", 72.00, 60.00, 150, "VEGETARIAN,GLUTEN_FREE", "Long-shelf-life homogenised UHT milk needing no boiling."),
    ("dairy-breakfast", "Butter", "Classic Salted Table Butter", "Sahyadri Dairy", 100, "g", 65.00, 54.00, 175, "VEGETARIAN,GLUTEN_FREE", "Creamy pasteurised salted butter for toast, parathas, and curries."),
    ("dairy-breakfast", "Butter", "Family Pack Salted Butter", "Sahyadri Dairy", 500, "g", 285.00, 242.00, 90, "VEGETARIAN,GLUTEN_FREE", "500 g value block of creamy salted table butter."),
    ("dairy-breakfast", "Butter", "Unsalted White Cooking Butter", "Sahyadri Dairy", 200, "g", 125.00, 104.00, 85, "VEGETARIAN,GLUTEN_FREE", "Pure unsalted dairy butter suited for baking and delicate sauces."),
    ("dairy-breakfast", "Cheese", "Individually Wrapped Cheese Slices", "Sahyadri Dairy", 200, "g", 145.00, 118.00, 120, "VEGETARIAN,GLUTEN_FREE", "10 smooth cheddar-blend slices for burgers and grilled sandwiches."),
    ("dairy-breakfast", "Cheese", "Classic Processed Cheese Cubes", "Sahyadri Dairy", 200, "g", 135.00, 110.00, 125, "VEGETARIAN,GLUTEN_FREE", "8 bite-sized creamy cheese cubes for snacking and grating."),
    ("dairy-breakfast", "Cheese", "Shredded Mozzarella Pizza Cheese", "Sahyadri Dairy", 200, "g", 155.00, 124.00, 95, "VEGETARIAN,GLUTEN_FREE", "Stretchy melt-friendly mozzarella cheese for homemade pizzas and pasta."),
    ("dairy-breakfast", "Paneer", "Fresh Malai Cottage Paneer", "Sahyadri Dairy", 200, "g", 95.00, 76.00, 140, "VEGETARIAN,GLUTEN_FREE", "Soft, vacuum-sealed whole-milk paneer blocks."),
    ("dairy-breakfast", "Paneer", "High-Protein Low Fat Paneer", "BasketIQ Select", 200, "g", 105.00, 83.00, 90, "VEGETARIAN,GLUTEN_FREE", "Firm paneer crafted from skimmed milk with higher protein per serving."),
    ("dairy-breakfast", "Curd & Yogurt", "Thick Natural Set Curd (Dahi)", "Sahyadri Dairy", 400, "g", 45.00, 36.00, 160, "VEGETARIAN,GLUTEN_FREE", "Creamy probiotic dahi set gently in food-grade tubs."),
    ("dairy-breakfast", "Curd & Yogurt", "Plain Unsweetened Greek Yogurt", "BasketIQ Select", 200, "g", 65.00, 49.00, 85, "VEGETARIAN,GLUTEN_FREE", "Strained thick Greek yogurt packed with live cultures and protein."),
    ("dairy-breakfast", "Curd & Yogurt", "Alphonso Mango Fruit Yogurt", "Sahyadri Dairy", 100, "g", 35.00, 26.00, 110, "VEGETARIAN,GLUTEN_FREE", "Smooth stirred yogurt blended with real mango pulp."),
    ("dairy-breakfast", "Dairy Drinks", "Spiced Jeera Masala Buttermilk", "Sahyadri Dairy", 200, "ml", 20.00, 15.00, 180, "VEGETARIAN,GLUTEN_FREE", "Refreshing churned chaas seasoned with roasted cumin and ginger."),
    ("dairy-breakfast", "Cream", "Fresh Sterilised Cooking Cream", "Sahyadri Dairy", 250, "ml", 72.00, 57.00, 115, "VEGETARIAN,GLUTEN_FREE", "25% milk-fat fresh cream for makhani gravies and desserts."),
    ("dairy-breakfast", "Dairy Staples", "Instant Skimmed Milk Powder", "Sahyadri Dairy", 400, "g", 215.00, 178.00, 80, "VEGETARIAN,GLUTEN_FREE", "Dissolves quickly in warm water for tea, coffee, and sweets."),
    ("dairy-breakfast", "Dairy Drinks", "Belgian Chocolate Flavoured Milk", "Sahyadri Dairy", 200, "ml", 35.00, 26.00, 140, "VEGETARIAN,GLUTEN_FREE", "Chilled ready-to-drink chocolate milk bottle."),
    ("dairy-breakfast", "Dairy Drinks", "Kesar Badam Flavoured Milk", "Sahyadri Dairy", 200, "ml", 40.00, 30.00, 130, "VEGETARIAN,GLUTEN_FREE", "Saffron and almond infused toned milk beverage."),
    ("dairy-breakfast", "Eggs", "Farm Fresh Brown Eggs (Pack of 6)", "Sahyadri Dairy", 6, "pcs", 68.00, 53.00, 140, "EGGETARIAN,GLUTEN_FREE", "Clean-washed protein-rich brown shell eggs."),

    # --- 4. Beverages (20) ---
    ("beverages", "Tea", "Assam Strong CTC Black Tea", "Nilgiri Leaf", 250, "g", 135.00, 102.00, 160, "VEGETARIAN,GLUTEN_FREE", "Rich malty Assam CTC granules for brisk morning masala chai."),
    ("beverages", "Tea", "Assam CTC Tea Economy Pack", "Nilgiri Leaf", 500, "g", 255.00, 198.00, 100, "VEGETARIAN,GLUTEN_FREE", "500 g family pack of brisk Assam CTC tea."),
    ("beverages", "Tea", "Darjeeling First Flush Leaf Tea", "Nilgiri Leaf", 250, "g", 220.00, 162.00, 75, "VEGETARIAN,GLUTEN_FREE", "Floral, delicate whole-leaf black tea from Darjeeling gardens."),
    ("beverages", "Tea", "Tulsi Lemon Green Tea (25 Bags)", "Nilgiri Leaf", 25, "pcs", 145.00, 104.00, 110, "VEGETARIAN,GLUTEN_FREE", "Antioxidant-rich green tea bags infused with sacred tulsi and lemon."),
    ("beverages", "Tea", "Cardamom Masala Chai Premix", "Nilgiri Leaf", 200, "g", 120.00, 86.00, 95, "VEGETARIAN,GLUTEN_FREE", "Instant aromatic cardamom tea premix—just add hot water."),
    ("beverages", "Coffee", "Classic Granulated Instant Coffee", "Nilgiri Leaf", 100, "g", 195.00, 144.00, 130, "VEGETARIAN,GLUTEN_FREE", "100% pure roasted Arabica & Robusta agglomerated instant coffee."),
    ("beverages", "Coffee", "Rich Instant Coffee Pouch", "Nilgiri Leaf", 50, "g", 105.00, 78.00, 150, "VEGETARIAN,GLUTEN_FREE", "Compact 50 g refill pouch of smooth instant coffee."),
    ("beverages", "Coffee", "Madras Filter Coffee Powder (80:20)", "Nilgiri Leaf", 250, "g", 165.00, 122.00, 115, "VEGETARIAN,GLUTEN_FREE", "Authentic 80% coffee and 20% chicory South Indian filter roast."),
    ("beverages", "Coffee", "Unsweetened Cold Brew Coffee Can", "BasketIQ Select", 250, "ml", 85.00, 60.00, 90, "VEGETARIAN,GLUTEN_FREE", "18-hour slow-steeped ready-to-drink smooth black cold brew."),
    ("beverages", "Juices", "Alphonso Mango Fruit Juice", "OrchardPure", 1, "L", 115.00, 84.00, 140, "VEGETARIAN,GLUTEN_FREE", "Refreshing mango juice blend with no added synthetic colours."),
    ("beverages", "Juices", "Valencia Orange Fruit Juice", "OrchardPure", 1, "L", 125.00, 92.00, 125, "VEGETARIAN,GLUTEN_FREE", "Tangy citrus orange juice enriched with Vitamin C."),
    ("beverages", "Juices", "Mixed Tropical Fruit Nectar", "OrchardPure", 1, "L", 120.00, 88.00, 130, "VEGETARIAN,GLUTEN_FREE", "Blend of apple, guava, pineapple, mango, and passionfruit."),
    ("beverages", "Juices", "Ruby Pomegranate Juice", "OrchardPure", 1, "L", 145.00, 106.00, 95, "VEGETARIAN,GLUTEN_FREE", "Rich antioxidant-packed pomegranate juice carton."),
    ("beverages", "Soft Drinks", "Sparkling Nimbu Lemon Drink", "OrchardPure", 750, "ml", 45.00, 32.00, 180, "VEGETARIAN,GLUTEN_FREE", "Crisp, fizzy lemon-lime refreshment bottle."),
    ("beverages", "Soft Drinks", "Classic Fizzy Cola Bottle", "OrchardPure", 750, "ml", 45.00, 32.00, 190, "VEGETARIAN,GLUTEN_FREE", "Chilled carbonated cola beverage for parties and meals."),
    ("beverages", "Soft Drinks", "Spiced Ginger Ale Can", "OrchardPure", 300, "ml", 40.00, 28.00, 110, "VEGETARIAN,GLUTEN_FREE", "Zesty sparkling ginger ale in a sleek aluminium can."),
    ("beverages", "Water", "Packaged Natural Mineral Water", "PureSpring", 1, "L", 20.00, 13.00, 300, "VEGETARIAN,GLUTEN_FREE", "UV-filtered balanced mineral drinking water."),
    ("beverages", "Water", "Tender Green Coconut Water", "OrchardPure", 200, "ml", 45.00, 32.00, 150, "VEGETARIAN,GLUTEN_FREE", "Natural electrolyte-rich tender coconut water."),
    ("beverages", "Drink Mixes", "Instant Lemon Iced Tea Powder", "Nilgiri Leaf", 250, "g", 110.00, 79.00, 90, "VEGETARIAN,GLUTEN_FREE", "Dissolves in cold water for refreshing lemon iced tea."),
    ("beverages", "Health Drinks", "Chocolate Malt Nutrition Drink", "BasketIQ Pantry", 500, "g", 245.00, 188.00, 100, "VEGETARIAN", "Malted barley and cocoa nutrition drink fortified with vitamins."),

    # --- 5. Cooking Oils & Spices (20) ---
    ("cooking-oils-spices", "Oils", "Refined Sunflower Cooking Oil", "BasketIQ Pantry", 1, "L", 145.00, 121.00, 160, "VEGETARIAN,GLUTEN_FREE", "Light, Vitamin A & D fortified sunflower oil for daily frying and sauteing."),
    ("cooking-oils-spices", "Oils", "Cold Pressed Groundnut Oil", "Deccan Harvest", 1, "L", 225.00, 182.00, 110, "VEGETARIAN,GLUTEN_FREE", "Traditional wood-pressed aromatic peanut oil with high smoke point."),
    ("cooking-oils-spices", "Oils", "Kachi Ghani Mustard Oil", "Deccan Harvest", 1, "L", 195.00, 158.00, 120, "VEGETARIAN,GLUTEN_FREE", "Pungent cold-pressed mustard oil for pickles and North Indian dishes."),
    ("cooking-oils-spices", "Oils", "Physically Refined Rice Bran Oil", "BasketIQ Select", 1, "L", 175.00, 142.00, 105, "VEGETARIAN,GLUTEN_FREE", "Heart-friendly oryzanol-rich rice bran cooking oil."),
    ("cooking-oils-spices", "Ghee", "Pure Bilona Desi Cow Ghee", "Sahyadri Dairy", 500, "ml", 349.00, 282.00, 115, "VEGETARIAN,GLUTEN_FREE", "Aromatic granular cow ghee prepared using traditional cultured butter."),
    ("cooking-oils-spices", "Oils", "Mediterranean Extra Virgin Olive Oil", "BasketIQ Select", 500, "ml", 495.00, 385.00, 70, "VEGETARIAN,GLUTEN_FREE", "First cold-pressed olive oil for dressings, pastas, and roasting."),
    ("cooking-oils-spices", "Ground Spices", "Salem High-Curcumin Turmeric Powder", "HaldiSpice", 200, "g", 68.00, 49.00, 160, "VEGETARIAN,GLUTEN_FREE", "Vibrant golden haldi powder ground from sun-dried Salem turmeric."),
    ("cooking-oils-spices", "Ground Spices", "Kashmiri Lal Mirch Chilli Powder", "HaldiSpice", 200, "g", 115.00, 84.00, 145, "VEGETARIAN,GLUTEN_FREE", "Rich crimson chilli powder offering deep colour with mild heat."),
    ("cooking-oils-spices", "Ground Spices", "Roasted Coriander Dhaniya Powder", "HaldiSpice", 200, "g", 65.00, 47.00, 150, "VEGETARIAN,GLUTEN_FREE", "Fragrant ground coriander seeds for thickening Indian gravies."),
    ("cooking-oils-spices", "Whole Spices", "Whole Cumin Seeds (Jeera)", "HaldiSpice", 200, "g", 118.00, 88.00, 130, "VEGETARIAN,GLUTEN_FREE", "Bold aromatic cumin seeds essential for tadka and tempering."),
    ("cooking-oils-spices", "Blended Masalas", "Royal Garam Masala Powder", "HaldiSpice", 100, "g", 82.00, 58.00, 140, "VEGETARIAN,GLUTEN_FREE", "Slow-roasted blend of cinnamon, cloves, cardamom, and nutmeg."),
    ("cooking-oils-spices", "Blended Masalas", "Udupi Sambar Masala Powder", "HaldiSpice", 100, "g", 68.00, 48.00, 120, "VEGETARIAN,GLUTEN_FREE", "Authentic South Indian roasted lentil and spice sambar blend."),
    ("cooking-oils-spices", "Blended Masalas", "All-Purpose Kitchen King Masala", "HaldiSpice", 100, "g", 78.00, 55.00, 125, "VEGETARIAN,GLUTEN_FREE", "Versatile curry spice mix for paneer, mixed veg, and dry sabzis."),
    ("cooking-oils-spices", "Whole Spices", "Malabar Black Peppercorns", "HaldiSpice", 100, "g", 125.00, 90.00, 100, "VEGETARIAN,GLUTEN_FREE", "Bold aromatic black pepper whole berries for grinding fresh."),
    ("cooking-oils-spices", "Whole Spices", "Green Cardamom Pods (Elaichi)", "HaldiSpice", 50, "g", 145.00, 105.00, 90, "VEGETARIAN,GLUTEN_FREE", "Fragrant bold green elaichi pods for chai, biryani, and desserts."),
    ("cooking-oils-spices", "Herbs", "Sun-Dried Kasuri Methi Leaves", "HaldiSpice", 50, "g", 38.00, 26.00, 110, "VEGETARIAN,GLUTEN_FREE", "Aromatic dried fenugreek leaves for finishing rich curries."),
    ("cooking-oils-spices", "Blended Masalas", "Tangy Chaat Masala Seasoning", "HaldiSpice", 100, "g", 62.00, 44.00, 120, "VEGETARIAN,GLUTEN_FREE", "Zesty black salt and amchur blend for fruits, snacks, and chaat."),
    ("cooking-oils-spices", "Condiments", "Rich Classic Tomato Ketchup", "BasketIQ Pantry", 500, "g", 110.00, 79.00, 150, "VEGETARIAN,GLUTEN_FREE", "Thick, tangy vine-ripened tomato ketchup squeeze bottle."),
    ("cooking-oils-spices", "Sauces", "Fermented Dark Soy Sauce", "BasketIQ Pantry", 200, "ml", 65.00, 46.00, 120, "VEGETARIAN", "Rich umami soy sauce for fried rice, noodles, and stir-fries."),
    ("cooking-oils-spices", "Sauces", "Spicy Red Chilli Garlic Sauce", "BasketIQ Pantry", 200, "g", 75.00, 53.00, 115, "VEGETARIAN", "Fiery chilli and roasted garlic dipping & cooking sauce."),

    # --- 6. Instant & Ready-to-Cook Foods (15) ---
    ("instant-ready-to-cook", "Noodles", "Classic Masala Instant Noodles", "QuickBite", 70, "g", 15.00, 11.50, 300, "VEGETARIAN", "2-minute comforting masala noodles with signature spice tastemaker."),
    ("instant-ready-to-cook", "Noodles", "Classic Masala Noodles 4-Pack", "QuickBite", 280, "g", 58.00, 45.00, 180, "VEGETARIAN", "Family 4-pack of popular instant masala noodles."),
    ("instant-ready-to-cook", "Noodles", "Whole Wheat Veg Atta Noodles", "QuickBite", 280, "g", 95.00, 70.00, 120, "VEGETARIAN", "Whole wheat noodles packed with dehydrated carrots and peas."),
    ("instant-ready-to-cook", "Pasta", "Durum Wheat Penne Rigate Pasta", "QuickBite", 500, "g", 115.00, 82.00, 110, "VEGETARIAN", "100% durum wheat semolina penne that holds sauces cleanly."),
    ("instant-ready-to-cook", "Pasta", "Durum Wheat Fusilli Spiral Pasta", "QuickBite", 500, "g", 115.00, 82.00, 105, "VEGETARIAN", "Spiral durum wheat pasta ideal for pesto, arrabbiata, or baked pasta."),
    ("instant-ready-to-cook", "Vermicelli", "Roasted Semiya Vermicelli", "QuickBite", 400, "g", 55.00, 40.00, 130, "VEGETARIAN", "Pre-roasted thin semolina vermicelli for upma and kheer."),
    ("instant-ready-to-cook", "Instant Meals", "Instant Khatta Meetha Poha Cup", "QuickBite", 80, "g", 45.00, 32.00, 110, "VEGETARIAN,GLUTEN_FREE", "Travel-friendly instant poha cup ready in 3 minutes with hot water."),
    ("instant-ready-to-cook", "Breakfast Mixes", "Instant Vegetable Upma Mix", "QuickBite", 200, "g", 65.00, 46.00, 100, "VEGETARIAN", "Quick semolina breakfast mix tempered with mustard and curry leaves."),
    ("instant-ready-to-cook", "Breakfast Mixes", "Crispy Dosa Instant Mix", "QuickBite", 500, "g", 110.00, 80.00, 115, "VEGETARIAN,GLUTEN_FREE", "Just add water and curd to make 15 crisp golden dosas."),
    ("instant-ready-to-cook", "Breakfast Mixes", "Soft Fluffy Idli Mix", "QuickBite", 500, "g", 105.00, 76.00, 120, "VEGETARIAN,GLUTEN_FREE", "Traditional rice and urad dal instant mix for steamed idlis."),
    ("instant-ready-to-cook", "Gravies", "Paneer Makhani Ready Cooking Gravy", "QuickBite", 250, "g", 99.00, 70.00, 95, "VEGETARIAN,GLUTEN_FREE", "Slow-simmered tomato-cashew-butter gravy base—add paneer and heat."),
    ("instant-ready-to-cook", "Soups", "Sweet Corn Vegetable Soup Mix", "QuickBite", 50, "g", 55.00, 38.00, 140, "VEGETARIAN", "Creamy instant sweet corn soup with real corn kernels (serves 4)."),
    ("instant-ready-to-cook", "Soups", "Hot & Sour Vegetable Soup Mix", "QuickBite", 50, "g", 55.00, 38.00, 135, "VEGETARIAN", "Tangy peppery soup mix with dehydrated cabbage and carrots."),
    ("instant-ready-to-cook", "Oats", "Classic Masala Instant Oats", "QuickBite", 400, "g", 135.00, 98.00, 110, "VEGETARIAN", "Savoury wholegrain oats seasoned with Indian spices and veggies."),
    ("instant-ready-to-cook", "Ready Meals", "Heat & Eat Dal Makhani Pouch", "QuickBite", 300, "g", 125.00, 88.00, 90, "VEGETARIAN,GLUTEN_FREE", "Retort-packed black urad dal slow-cooked with butter and cream."),

    # --- 7. Household Essentials (20) ---
    ("household-essentials", "Laundry", "Active Clean Detergent Powder", "PureHome", 1, "kg", 199.00, 145.00, 140, "NON_FOOD", "Deep-stain enzyme laundry powder for bright whites and colours."),
    ("household-essentials", "Laundry", "Front Load Liquid Detergent", "PureHome", 1, "L", 245.00, 178.00, 110, "NON_FOOD", "Low-foam pH-neutral liquid detergent protecting washing machines."),
    ("household-essentials", "Laundry", "Morning Fresh Fabric Conditioner", "PureHome", 500, "ml", 145.00, 102.00, 105, "NON_FOOD", "After-wash fabric softener leaving clothes fragrant and static-free."),
    ("household-essentials", "Dishwash", "Active Lemon Dishwashing Liquid", "PureHome", 500, "ml", 115.00, 82.00, 150, "NON_FOOD", "Concentrated grease-cutting lemon gel gentle on hands."),
    ("household-essentials", "Dishwash", "Power Lemon Dishwash Bar", "PureHome", 250, "g", 28.00, 20.00, 220, "NON_FOOD", "Anti-soggy dishwashing bar removing burnt oil residue."),
    ("household-essentials", "Cleaners", "Pine Disinfectant Floor Cleaner", "PureHome", 1, "L", 165.00, 116.00, 130, "NON_FOOD", "99.9% germ-kill surface and floor disinfectant with pine freshness."),
    ("household-essentials", "Cleaners", "Thick Citrus Toilet Bowl Cleaner", "PureHome", 500, "ml", 98.00, 68.00, 140, "NON_FOOD", "Angled-neck limescale and stain removing toilet cleaner."),
    ("household-essentials", "Cleaners", "Streak-Free Glass & Mirror Cleaner", "PureHome", 500, "ml", 110.00, 76.00, 110, "NON_FOOD", "Trigger spray cleaner for spotless windows, appliances, and mirrors."),
    ("household-essentials", "Paper & Tissues", "2-Ply Absorbent Kitchen Towels", "PureHome", 2, "pcs", 125.00, 88.00, 125, "NON_FOOD", "Two soft virgin-pulp absorbent kitchen paper towel rolls."),
    ("household-essentials", "Paper & Tissues", "Soft Facial Tissue Box (100 Pulls)", "PureHome", 100, "pcs", 85.00, 58.00, 130, "NON_FOOD", "2-ply ultra-soft facial tissues in a tabletop dispenser box."),
    ("household-essentials", "Waste Care", "Medium Drawstring Garbage Bags (30)", "PureHome", 30, "pcs", 115.00, 78.00, 140, "NON_FOOD", "Leak-proof medium bin liners (19×21 in) with tear-resistant seams."),
    ("household-essentials", "Tools", "Heavy Duty Kitchen Scrub Pads (3)", "PureHome", 3, "pcs", 55.00, 36.00, 160, "NON_FOOD", "Long-lasting abrasive sponge scrub pads for utensils."),
    ("household-essentials", "Tools", "Stainless Steel Utensil Scrubber (2)", "PureHome", 2, "pcs", 45.00, 29.00, 150, "NON_FOOD", "Rust-free coiled steel scrubbers for heavy cookware."),
    ("household-essentials", "Tools", "Microfiber Kitchen Cloths (Pack of 2)", "PureHome", 2, "pcs", 135.00, 92.00, 95, "NON_FOOD", "Lint-free high-absorbency microfiber wiping cloths."),
    ("household-essentials", "Fresheners", "Lavender Mist Room Air Freshener", "PureHome", 250, "ml", 155.00, 108.00, 100, "NON_FOOD", "Fine-mist aerosol room spray neutralizing kitchen and living odours."),
    ("household-essentials", "Cleaners", "Multi-Surface Disinfectant Spray", "PureHome", 400, "ml", 165.00, 114.00, 90, "NON_FOOD", "Quick-dry sanitizing spray for doorknobs, counters, and parcels."),
    ("household-essentials", "Kitchen Wrap", "Food-Grade Aluminium Foil Roll", "PureHome", 9, "m", 85.00, 59.00, 135, "NON_FOOD", "9-meter thick food-safe foil keeping rotis and tiffins warm."),
    ("household-essentials", "Kitchen Wrap", "Cling Film Food Wrap Roll", "PureHome", 30, "m", 95.00, 65.00, 110, "NON_FOOD", "Self-sealing transparent wrap for bowls, fruits, and leftovers."),
    ("household-essentials", "Pest Care", "Liquid Vaporiser Mosquito Refill", "PureHome", 45, "ml", 82.00, 56.00, 140, "NON_FOOD", "45-night low-smoke mosquito protection refill bottle."),
    ("household-essentials", "Storage", "Odour-Guard Naphthalene Balls", "PureHome", 200, "g", 65.00, 44.00, 120, "NON_FOOD", "Protective wardrobe moth repellent balls."),

    # --- 8. Personal Care (15) ---
    ("personal-care", "Oral Care", "Herbal Mint Complete Toothpaste", "Veda Care", 150, "g", 99.00, 68.00, 175, "NON_FOOD", "Clove, neem, and spearmint fluoride toothpaste for fresh breath."),
    ("personal-care", "Oral Care", "Activated Charcoal Toothpaste", "Veda Care", 100, "g", 115.00, 78.00, 120, "NON_FOOD", "Gentle enamel-safe whitening toothpaste with bamboo charcoal."),
    ("personal-care", "Oral Care", "Ultra-Soft Bristle Toothbrush (2)", "Veda Care", 2, "pcs", 75.00, 48.00, 150, "NON_FOOD", "Ergonomic twin-pack toothbrushes with tapered soft bristles."),
    ("personal-care", "Hair Care", "Tea Tree Anti-Dandruff Shampoo", "Veda Care", 340, "ml", 235.00, 162.00, 110, "NON_FOOD", "Sulphate-free purifying shampoo with tea tree oil and aloe."),
    ("personal-care", "Hair Care", "Argan Smooth Silk Conditioner", "Veda Care", 180, "ml", 185.00, 126.00, 95, "NON_FOOD", "Detangling moisture conditioner for soft, frizz-free hair."),
    ("personal-care", "Hair Care", "Pure Cold-Pressed Coconut Hair Oil", "Veda Care", 200, "ml", 115.00, 82.00, 140, "NON_FOOD", "Unrefined virgin coconut oil nourishing scalp and hair roots."),
    ("personal-care", "Bath & Body", "Mysore Sandalwood Bath Soap", "Veda Care", 125, "g", 55.00, 38.00, 200, "NON_FOOD", "Creamy vegetable-oil bathing bar with warm sandalwood aroma."),
    ("personal-care", "Bath & Body", "Sandalwood Soap Value Pack (3×125g)", "Veda Care", 375, "g", 155.00, 109.00, 120, "NON_FOOD", "Value pack of three nourishing sandalwood bathing bars."),
    ("personal-care", "Hand Care", "Neem & Tulsi Liquid Handwash", "Veda Care", 250, "ml", 99.00, 68.00, 160, "NON_FOOD", "Gentle antibacterial pump handwash enriched with glycerine."),
    ("personal-care", "Skin Care", "Aloe & Cucumber Gentle Face Wash", "Veda Care", 100, "ml", 135.00, 92.00, 115, "NON_FOOD", "Soap-free daily gel cleanser removing dirt without drying skin."),
    ("personal-care", "Bath & Body", "Citrus Mint Refreshing Body Wash", "Veda Care", 250, "ml", 175.00, 118.00, 100, "NON_FOOD", "Energizing shower gel with sweet orange peel and menthol."),
    ("personal-care", "Skin Care", "Shea & Vitamin E Body Moisturizer", "Veda Care", 200, "ml", 189.00, 129.00, 105, "NON_FOOD", "Fast-absorbing 24-hour hydrating body lotion."),
    ("personal-care", "Grooming", "Fresh Aqua Roll-On Deodorant", "Veda Care", 50, "ml", 165.00, 112.00, 110, "NON_FOOD", "Alcohol-free 48-hour odour protection roll-on."),
    ("personal-care", "Skin Care", "Pure Triple-Purified Petroleum Jelly", "Veda Care", 100, "g", 75.00, 50.00, 130, "NON_FOOD", "All-season skin protectant balm for dry lips, heels, and elbows."),
    ("personal-care", "Grooming", "Soothing Aloe Vera Shaving Foam", "Veda Care", 200, "g", 160.00, 110.00, 90, "NON_FOOD", "Rich protective lather for smooth, razor-burn-free shaves."),

    # --- 9. Bakery & Cereals (15) ---
    ("bakery-cereals", "Bread", "Classic White Sandwich Bread", "OvenBaked", 400, "g", 42.00, 32.00, 120, "VEGETARIAN", "Soft, freshly baked white bread slices for toast and sandwiches."),
    ("bakery-cereals", "Bread", "100% Whole Wheat Brown Bread", "OvenBaked", 400, "g", 48.00, 36.00, 130, "VEGETARIAN", "Zero-maida whole wheat sandwich loaf rich in natural fiber."),
    ("bakery-cereals", "Bread", "Flax & Chia Multigrain Bread", "BasketIQ Select", 400, "g", 60.00, 44.00, 90, "VEGETARIAN", "Artisan seeded loaf with oats, flax, sunflower, and chia seeds."),
    ("bakery-cereals", "Buns & Pav", "Sesame Topped Burger Buns (4 pcs)", "OvenBaked", 4, "pcs", 40.00, 29.00, 100, "VEGETARIAN", "Pillowy burger buns baked with toasted white sesame seeds."),
    ("bakery-cereals", "Buns & Pav", "Soft Mumbai Ladi Pav (6 pcs)", "OvenBaked", 6, "pcs", 35.00, 25.00, 120, "VEGETARIAN", "Fluffy bakery pav buns ideal for pav bhaji and vada pav."),
    ("bakery-cereals", "Cereals", "Original Golden Cornflakes", "MorningBowl", 475, "g", 229.00, 174.00, 115, "VEGETARIAN", "Crispy toasted cornflakes fortified with iron and B-vitamins."),
    ("bakery-cereals", "Cereals", "Hearty Wholegrain Rolled Oats", "MorningBowl", 1, "kg", 195.00, 146.00, 120, "VEGETARIAN", "100% wholegrain jumbo rolled oats for porridge and smoothies."),
    ("bakery-cereals", "Cereals", "Fruit & Nut Crunchy Muesli", "MorningBowl", 500, "g", 275.00, 204.00, 95, "VEGETARIAN", "Toasted multigrain clusters with raisins, papaya, and almonds."),
    ("bakery-cereals", "Cereals", "Choco Crunch Breakfast Cereal", "MorningBowl", 375, "g", 210.00, 156.00, 105, "VEGETARIAN", "Crunchy cocoa wheat loops that turn milk chocolatey."),
    ("bakery-cereals", "Spreads", "Mixed Fruit Jam Jar", "OrchardPure", 500, "g", 165.00, 120.00, 110, "VEGETARIAN,GLUTEN_FREE", "Spread made from 8 real fruit pulps—perfect with toast and rotis."),
    ("bakery-cereals", "Spreads", "Creamy Unsweetened Peanut Butter", "BasketIQ Select", 340, "g", 175.00, 126.00, 105, "VEGETARIAN,GLUTEN_FREE", "100% roasted peanut butter with 30 g protein per 100 g."),
    ("bakery-cereals", "Spreads", "Crunchy Roasted Peanut Butter", "BasketIQ Select", 340, "g", 185.00, 134.00, 100, "VEGETARIAN,GLUTEN_FREE", "Smooth peanut butter packed with crunchy roasted peanut chunks."),
    ("bakery-cereals", "Spreads", "Pure Multiflora Forest Honey", "Deccan Harvest", 500, "g", 249.00, 182.00, 95, "VEGETARIAN,GLUTEN_FREE", "NMR-tested pure raw wildflower honey with zero sugar syrup."),
    ("bakery-cereals", "Bakery", "Crispy Cardamom Tea Rusk", "OvenBaked", 300, "g", 58.00, 42.00, 130, "VEGETARIAN", "Twice-baked crunchy wheat suji toast flavoured with cardamom."),
    ("bakery-cereals", "Bakery", "Whole Wheat Pizza Base (Pack of 2)", "OvenBaked", 2, "pcs", 55.00, 39.00, 85, "VEGETARIAN", "Ready-to-bake soft 8-inch whole-wheat pizza crusts."),

    # --- 10. Fresh Produce (5 supporting items) ---
    ("fresh-produce", "Fruits", "Himachali Royal Red Apples", "FarmDirect", 1, "kg", 175.00, 136.00, 90, "VEGETARIAN,GLUTEN_FREE", "Crisp, sweet Himalayan apples hand-sorted for daily snacking."),
    ("fresh-produce", "Fruits", "Fresh Robusta Bananas (6 pcs)", "FarmDirect", 6, "pcs", 48.00, 36.00, 130, "VEGETARIAN,GLUTEN_FREE", "Naturally ripened energy-rich yellow bananas."),
    ("fresh-produce", "Vegetables", "Farm Fresh Hybrid Tomatoes", "FarmDirect", 1, "kg", 42.00, 31.00, 140, "VEGETARIAN,GLUTEN_FREE", "Ripe firm tomatoes for curries, gravies, and salads."),
    ("fresh-produce", "Vegetables", "Everyday Table Potatoes", "FarmDirect", 1, "kg", 34.00, 25.00, 180, "VEGETARIAN,GLUTEN_FREE", "Clean washed starchy potatoes for curries, fries, and parathas."),
    ("fresh-produce", "Vegetables", "Nashik Red Cooking Onions", "FarmDirect", 1, "kg", 38.00, 28.00, 175, "VEGETARIAN,GLUTEN_FREE", "Firm pungent red onions essential for Indian cooking bases."),
]


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s


def render_shape_svg(shape: str, primary: str, accent: str) -> str:
    if shape == "pouch":
        return f"""
        <path d="M125 96 L275 96 L288 310 Q288 328 270 328 L130 328 Q112 328 112 310 Z" fill="#FFFFFF" stroke="{primary}" stroke-width="5"/>
        <path d="M125 96 L275 96 L272 118 L128 118 Z" fill="{primary}"/>
        <rect x="136" y="142" width="128" height="96" rx="12" fill="{primary}" opacity="0.10"/>
        <circle cx="200" cy="190" r="28" fill="{accent}" opacity="0.9"/>
        """
    if shape == "bag":
        return f"""
        <path d="M130 88 Q200 102 270 88 L280 315 Q200 328 120 315 Z" fill="#FFFFFF" stroke="{primary}" stroke-width="5"/>
        <rect x="132" y="138" width="136" height="96" rx="14" fill="{accent}" opacity="0.22"/>
        <circle cx="200" cy="186" r="30" fill="{primary}"/>
        <circle cx="200" cy="186" r="14" fill="#A3E635"/>
        """
    if shape == "carton":
        return f"""
        <path d="M140 120 L200 84 L260 120 L260 324 L140 324 Z" fill="#FFFFFF" stroke="{primary}" stroke-width="5" stroke-linejoin="round"/>
        <path d="M140 120 L260 120" stroke="{primary}" stroke-width="4"/>
        <rect x="155" y="145" width="90" height="92" rx="10" fill="{accent}" opacity="0.2"/>
        <circle cx="200" cy="191" r="24" fill="{primary}"/>
        """
    if shape == "bottle":
        return f"""
        <rect x="176" y="72" width="48" height="28" rx="6" fill="{primary}"/>
        <path d="M174 100 L226 100 L248 148 L248 316 Q248 330 234 330 L166 330 Q152 330 152 316 L152 148 Z" fill="#FFFFFF" stroke="{primary}" stroke-width="5" stroke-linejoin="round"/>
        <rect x="160" y="164" width="80" height="96" rx="10" fill="{accent}" opacity="0.22"/>
        <circle cx="200" cy="212" r="22" fill="{primary}"/>
        """
    if shape == "jar":
        return f"""
        <rect x="148" y="84" width="104" height="28" rx="8" fill="{primary}"/>
        <rect x="132" y="114" width="136" height="214" rx="22" fill="#FFFFFF" stroke="{primary}" stroke-width="5"/>
        <rect x="146" y="148" width="108" height="96" rx="12" fill="{accent}" opacity="0.22"/>
        <circle cx="200" cy="196" r="24" fill="{primary}"/>
        """
    if shape == "tube":
        return f"""
        <path d="M146 92 L254 92 L238 292 L162 292 Z" fill="#FFFFFF" stroke="{primary}" stroke-width="5" stroke-linejoin="round"/>
        <rect x="174" y="292" width="52" height="34" rx="6" fill="{primary}"/>
        <rect x="162" y="132" width="76" height="86" rx="10" fill="{accent}" opacity="0.25"/>
        <circle cx="200" cy="175" r="20" fill="{primary}"/>
        """
    if shape == "produce":
        return f"""
        <circle cx="200" cy="205" r="78" fill="{accent}" opacity="0.22" stroke="{primary}" stroke-width="5"/>
        <path d="M200 127 Q218 96 244 104 Q226 132 200 127 Z" fill="{primary}"/>
        <circle cx="200" cy="205" r="34" fill="{primary}" opacity="0.9"/>
        """
    # box
    return f"""
    <rect x="122" y="96" width="156" height="230" rx="14" fill="#FFFFFF" stroke="{primary}" stroke-width="5"/>
    <rect x="138" y="128" width="124" height="98" rx="10" fill="{accent}" opacity="0.22"/>
    <circle cx="200" cy="177" r="25" fill="{primary}"/>
    """


def build_product_svg(sku: str, name: str, subcat: str, unit_label: str, cat_meta: dict) -> str:
    bg, primary, accent = cat_meta["palette"]
    shape_svg = render_shape_svg(cat_meta["shape"], primary, accent)
    short_title = name[:26] + ("..." if len(name) > 26 else "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="{html.escape(name)}">
  <rect width="400" height="400" fill="{bg}"/>
  <ellipse cx="200" cy="340" rx="108" ry="14" fill="{primary}" opacity="0.12"/>
  {shape_svg}
  <rect x="30" y="24" width="96" height="26" rx="13" fill="#10271F"/>
  <text x="78" y="41" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" font-weight="700" fill="#A3E635">{html.escape(sku)}</text>
  <rect x="276" y="24" width="94" height="26" rx="13" fill="#FFFFFF" stroke="{primary}" stroke-width="1.5"/>
  <text x="323" y="41" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" font-weight="700" fill="#18201B">{html.escape(unit_label)}</text>
  <text x="200" y="268" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="700" fill="{primary}">{html.escape(subcat.upper())}</text>
  <text x="200" y="368" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" font-weight="700" fill="#18201B">{html.escape(short_title)}</text>
  <text x="200" y="386" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" fill="#4B5563">BasketIQ Demo Packaging Illustration</text>
</svg>
"""


def build_category_svg(cat_meta: dict) -> str:
    bg, primary, accent = cat_meta["palette"]
    shape_svg = render_shape_svg(cat_meta["shape"], primary, accent)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="{html.escape(cat_meta['name'])}">
  <rect width="400" height="400" fill="{bg}"/>
  {shape_svg}
  <text x="200" y="368" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" font-weight="700" fill="#10271F">{html.escape(cat_meta['name'])}</text>
</svg>
"""


def build_placeholder_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="BasketIQ Product">
  <rect width="400" height="400" fill="#FAFAF5"/>
  <rect x="110" y="100" width="180" height="190" rx="18" fill="#FFFFFF" stroke="#10271F" stroke-width="5"/>
  <circle cx="200" cy="195" r="32" fill="#A3E635"/>
  <text x="200" y="346" text-anchor="middle" font-family="Arial, sans-serif" font-size="15" font-weight="700" fill="#10271F">BasketIQ Retail Item</text>
</svg>
"""


def main():
    assert len(PRODUCTS_SPEC) == 180, f"Expected 180 products, got {len(PRODUCTS_SPEC)}"
    PROD_IMG_DIR.mkdir(parents=True, exist_ok=True)
    CAT_IMG_DIR.mkdir(parents=True, exist_ok=True)
    CATALOGUE_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)

    cat_by_slug = {c["slug"]: c for c in CATEGORIES}
    manifest_assets = []

    categories_payload = []
    for c in CATEGORIES:
        cat_rel_url = f"/images/categories/{c['slug']}.svg"
        cat_file = CAT_IMG_DIR / f"{c['slug']}.svg"
        cat_svg = build_category_svg(c)
        cat_file.write_text(cat_svg, encoding="utf-8")
        manifest_assets.append({
            "sku": f"CAT-{c['slug']}",
            "imagePath": cat_rel_url,
            "imageSource": "BasketIQ local vector category illustration (generated)",
            "licenseStatus": "Project-owned original SVG asset",
            "dimensions": "400x400",
            "fileSizeBytes": cat_file.stat().st_size,
        })
        categories_payload.append({
            "slug": c["slug"],
            "name": c["name"],
            "description": c["description"],
            "icon": c["icon"],
            "displayOrder": c["displayOrder"],
            "imageUrl": cat_rel_url,
            "active": True,
        })

    placeholder_file = PROD_IMG_DIR / "placeholder.svg"
    placeholder_file.write_text(build_placeholder_svg(), encoding="utf-8")

    products_payload = []
    for idx, spec in enumerate(PRODUCTS_SPEC, start=1):
        cat_slug, subcat, name, brand, qty, pkg_unit, price, cost_price, stock, dietary, desc = spec
        sku = f"BIQ-{idx:03d}"
        unit_display = f"{int(qty) if float(qty).is_integer() else qty} {pkg_unit}"
        img_rel_url = f"/images/products/{sku}.svg"
        img_file = PROD_IMG_DIR / f"{sku}.svg"
        svg_text = build_product_svg(sku, name, subcat, unit_display, cat_by_slug[cat_slug])
        img_file.write_text(svg_text, encoding="utf-8")

        manifest_assets.append({
            "sku": sku,
            "imagePath": img_rel_url,
            "imageSource": "BasketIQ local vector packaging illustration (generated)",
            "licenseStatus": "Project-owned original SVG asset",
            "dimensions": "400x400",
            "fileSizeBytes": img_file.stat().st_size,
        })

        products_payload.append({
            "sku": sku,
            "name": f"{name} — {unit_display}",
            "slug": f"{slugify(name)}-{slugify(unit_display)}-{sku.lower()}",
            "categorySlug": cat_slug,
            "subcategory": subcat,
            "brand": brand,
            "description": desc,
            "packageQty": qty,
            "packageUnit": pkg_unit,
            "unit": unit_display,
            "price": round(price, 2),
            "costPrice": round(cost_price, 2),
            "costPriceSource": "SYNTHETIC_DEMO",
            "stockQuantity": stock,
            "imageUrl": img_rel_url,
            "active": True,
            "provenance": "BASKETIQ_DEMO",
            "dietaryTags": dietary,
        })

    catalogue_doc = {
        "version": "1.0.0",
        "brand": "BasketIQ",
        "currency": "INR",
        "pricingDisclaimer": "Seeded demonstration Indian retail prices and synthetic demo cost prices for academic MBA demonstration.",
        "categories": categories_payload,
        "products": products_payload,
    }
    CATALOGUE_OUT.write_text(json.dumps(catalogue_doc, indent=2), encoding="utf-8")

    manifest_doc = {
        "version": "1.0.0",
        "assetCount": len(manifest_assets),
        "productsCount": len(products_payload),
        "categoriesCount": len(categories_payload),
        "assets": manifest_assets,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest_doc, indent=2), encoding="utf-8")

    print(f"Generated {len(categories_payload)} categories, {len(products_payload)} products, and {len(manifest_assets)} local SVG assets.")


if __name__ == "__main__":
    main()
