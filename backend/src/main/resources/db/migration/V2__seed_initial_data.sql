-- Flyway Migration V2: Initial Seed Data

-- Initial Users (Passwords: Admin@12345 and User@12345, bcrypt cost 10)
INSERT INTO users (id, name, email, password_hash, role) VALUES
(1, 'Admin User', 'admin@smartgrocery.com', '$2a$10$BR/NREC4TtHxMIBOjCze0.AyJHiQ.zsU8HbmYC4g1QfNuxFg8Iata', 'ROLE_ADMIN'),
(2, 'Rahul Sharma', 'customer@smartgrocery.com', '$2a$10$5IQ8mNPGtRdZVFD/xETA7OF9KqAUSuEuvAXH21G0RIW0UQQhZeYFW', 'ROLE_USER');

-- Categories
INSERT INTO categories (id, name, description, icon, image_url) VALUES
(1, 'Fresh Produce', 'Farm-fresh vegetables, organic greens, and seasonal fruits', 'Carrot', 'https://images.unsplash.com/photo-1610832958506-aa56368176cf?auto=format&fit=crop&w=600&q=80'),
(2, 'Dairy & Eggs', 'Milk, butter, paneer, yogurt, and farm fresh eggs', 'Milk', 'https://images.unsplash.com/photo-1528750997573-59b89d56f4f7?auto=format&fit=crop&w=600&q=80'),
(3, 'Grains & Flours', 'Basmati rice, whole wheat atta, oats, and flours', 'Wheat', 'https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=600&q=80'),
(4, 'Spices & Seasonings', 'Whole spices, ground masalas, herbs, and salts', 'Flame', 'https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80'),
(5, 'Cooking Oils & Ghee', 'Pure desi ghee, mustard oil, olive oil, and sunflower oil', 'Droplets', 'https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=600&q=80'),
(6, 'Bakery & Bread', 'Fresh artisanal bread, buns, pav, and cookies', 'Cookie', 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=600&q=80'),
(7, 'Pulses & Lentils', 'Toor dal, moong dal, chana, and rajma', 'Sparkles', 'https://images.unsplash.com/photo-1515543237350-b3eea1ec8082?auto=format&fit=crop&w=600&q=80'),
(8, 'Snacks & Beverages', 'Tea, coffee, chips, and healthy dry fruits', 'Coffee', 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=600&q=80');

-- Products
INSERT INTO products (id, name, description, category_id, brand, price, unit, stock_quantity, image_url, active) VALUES
-- Category 1: Fresh Produce
(1, 'Fresh Red Tomatoes (Tamatar)', 'Ripe, juicy local farm tomatoes perfect for curries and salads.', 1, 'FarmFresh', 40.00, '1 kg', 150, 'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=600&q=80', TRUE),
(2, 'Fresh Red Onions (Pyaaz)', 'Pungent, firm quality red onions for daily cooking.', 1, 'FarmFresh', 35.00, '1 kg', 200, 'https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=600&q=80', TRUE),
(3, 'Green Bell Pepper (Capsicum / Shimla Mirch)', 'Crisp green capsicum rich in vitamin C.', 1, 'OrganicRoots', 45.00, '500g', 80, 'https://images.unsplash.com/photo-1563565375-f3fdfdbefa83?auto=format&fit=crop&w=600&q=80', TRUE),
(4, 'Fresh Garlic (Lehsun)', 'Aromatic whole garlic bulbs.', 1, 'FarmFresh', 60.00, '250g', 90, 'https://images.unsplash.com/photo-1540148426945-6cf22a6b2383?auto=format&fit=crop&w=600&q=80', TRUE),
(5, 'Fresh Ginger (Adrak)', 'Spicy, fresh ginger roots.', 1, 'FarmFresh', 50.00, '250g', 110, 'https://images.unsplash.com/photo-1615485290382-441e4d049cb5?auto=format&fit=crop&w=600&q=80', TRUE),
(6, 'Fresh Coriander Leaves (Dhaniya)', 'Freshly cut green coriander bunch for aromatic garnishing.', 1, 'FarmFresh', 20.00, '1 bunch (150g)', 120, 'https://images.unsplash.com/photo-1599940824399-b87987ceb72a?auto=format&fit=crop&w=600&q=80', TRUE),
(7, 'Fresh Green Chillies', 'Hot and spicy green chillies.', 1, 'FarmFresh', 25.00, '200g', 100, 'https://images.unsplash.com/photo-1588252303782-cb80119abd6d?auto=format&fit=crop&w=600&q=80', TRUE),
(8, 'Potatoes (Aloo)', 'High quality table potatoes for boiling and frying.', 1, 'FarmFresh', 30.00, '1 kg', 250, 'https://images.unsplash.com/photo-1518977676601-b53f82aba655?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 2: Dairy & Eggs
(9, 'Fresh Malai Paneer', 'Soft, rich cottage cheese made from fresh whole milk.', 2, 'Amul', 95.00, '200g', 85, 'https://images.unsplash.com/photo-1568651310656-7491cfd5f6e8?auto=format&fit=crop&w=600&q=80', TRUE),
(10, 'Salted Butter', 'Delicious, creamy golden table butter.', 2, 'Amul', 58.00, '100g', 140, 'https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?auto=format&fit=crop&w=600&q=80', TRUE),
(11, 'Fresh Cooking Cream', 'Low fat sterilised fresh cream for smooth curries and desserts.', 2, 'Amul', 68.00, '250ml', 70, 'https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=600&q=80', TRUE),
(12, 'Pasteurised Cow Milk', 'Full cream pasteurised nutritious cow milk.', 2, 'Mother Dairy', 34.00, '500ml', 160, 'https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=600&q=80', TRUE),
(13, 'Natural Set Curd / Dahi', 'Thick, creamy probiotic dahi.', 2, 'Amul', 40.00, '400g', 95, 'https://images.unsplash.com/photo-1488477181946-6428a0291777?auto=format&fit=crop&w=600&q=80', TRUE),
(14, 'Farm Fresh Brown Eggs (Pack of 6)', 'Protein-rich clean brown eggs from free-range farms.', 2, 'Eggoz', 65.00, '6 pcs', 110, 'https://images.unsplash.com/photo-1516448620398-c5f44bf9f441?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 3: Grains & Flours
(15, 'Royal Basmati Rice', 'Extra long grain aromatic basmati rice aged to perfection.', 3, 'India Gate', 140.00, '1 kg', 100, 'https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=600&q=80', TRUE),
(16, 'Whole Wheat Chakki Atta', '100% whole wheat flour with natural dietary fiber.', 3, 'Aashirvaad', 260.00, '5 kg', 80, 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=600&q=80', TRUE),
(17, 'Rolled Oats', 'Gluten-free high fiber rolled oats for breakfast.', 3, 'Quaker', 190.00, '1 kg', 60, 'https://images.unsplash.com/photo-1586444248902-2f64eddc13df?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 4: Spices & Seasonings
(18, 'Garam Masala Powder', 'Authentic blend of aromatic spices for authentic curries.', 4, 'Everest', 75.00, '100g', 120, 'https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80', TRUE),
(19, 'Kashmiri Red Chilli Powder', 'Vibrant red colour with gentle heat.', 4, 'MDH', 80.00, '100g', 130, 'https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80', TRUE),
(20, 'Turmeric Powder (Haldi)', 'High curcumin golden turmeric powder.', 4, 'Tata Sampann', 45.00, '100g', 140, 'https://images.unsplash.com/photo-1615485290382-441e4d049cb5?auto=format&fit=crop&w=600&q=80', TRUE),
(21, 'Cumin Seeds (Jeera)', 'Fragrant whole cumin seeds for tempering.', 4, 'Catch', 95.00, '200g', 90, 'https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80', TRUE),
(22, 'Kasuri Methi (Fenugreek Leaves)', 'Sun-dried fragrant fenugreek leaves.', 4, 'Kasuri', 35.00, '50g', 75, 'https://images.unsplash.com/photo-1599940824399-b87987ceb72a?auto=format&fit=crop&w=600&q=80', TRUE),
(23, 'Iodized Crystal Salt', 'Vacuum evaporated pure edible salt.', 4, 'Tata Salt', 28.00, '1 kg', 300, 'https://images.unsplash.com/photo-1518110925495-5fe2fda0442c?auto=format&fit=crop&w=600&q=80', TRUE),
(24, 'Whole Cashews (Kaju)', 'Rich, buttery whole cashew nuts.', 4, 'NuttyGritties', 210.00, '250g', 60, 'https://images.unsplash.com/photo-1536591375315-1b83683e321c?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 5: Cooking Oils & Ghee
(25, 'Pure Desi Cow Ghee', 'Traditional bilona method fragrant cow ghee.', 5, 'Amul', 320.00, '500ml', 85, 'https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=600&q=80', TRUE),
(26, 'Refined Sunflower Oil', 'Light and healthy enriched sunflower cooking oil.', 5, 'Fortune', 165.00, '1 L', 120, 'https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 6: Bakery & Bread
(27, '100% Whole Wheat Bread', 'Fresh baked soft whole wheat sandwich bread.', 6, 'Harvest Gold', 45.00, '400g', 50, 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=600&q=80', TRUE),
(28, 'Fresh Pav Buns (Pack of 6)', 'Soft Mumbai style bakery pav buns.', 6, 'English Oven', 35.00, '6 pcs', 60, 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=600&q=80', TRUE),

-- Category 7: Pulses & Lentils
(29, 'Unpolished Toor Dal', 'Protein-rich yellow arhar dal.', 7, 'Tata Sampann', 170.00, '1 kg', 110, 'https://images.unsplash.com/photo-1515543237350-b3eea1ec8082?auto=format&fit=crop&w=600&q=80', TRUE),
(30, 'Split Moong Dal (Yellow)', 'Easy to digest light split moong dal.', 7, 'Tata Sampann', 145.00, '1 kg', 95, 'https://images.unsplash.com/photo-1515543237350-b3eea1ec8082?auto=format&fit=crop&w=600&q=80', TRUE);

-- Initial Reviews
INSERT INTO reviews (user_id, product_id, rating, review_text) VALUES
(2, 9, 5, 'Amazingly soft and fresh paneer! Cooked paneer butter masala and it turned out restaurant style.'),
(2, 1, 4, 'Firm and juicy tomatoes, great value.'),
(2, 15, 5, 'Exceptional fragrance and long grains. Best basmati rice brand.');
