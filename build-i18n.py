#!/usr/bin/env python3
"""Generate /zh /ja /ko pages from the English index.html + menu.html.

Workflow: edit the English pages (and these dictionaries when copy changes),
then run:  python3 build-i18n.py
Never edit the generated files by hand.

Translations are drafts — have a native speaker review before launch.
"""
import html, json, os, re, subprocess, tempfile
from pathlib import Path
from datetime import date

LANGS = {
    "zh": {"code": "zh-CN", "og": "zh_CN", "font": "Noto+Sans+SC", "label": "中文"},
    "ja": {"code": "ja",    "og": "ja_JP", "font": "Noto+Sans+JP", "label": "日本語"},
    "ko": {"code": "ko",    "og": "ko_KR", "font": "Noto+Sans+KR", "label": "한국어"},
}

T = {
"zh": {
 # ---- Round G: menu restructure ----
 "Banana Leaf with Herbal Ponni White Rice": "香蕉叶草本粳米白饭套餐",
 "Banana Leaf with Basmati Ghee Rice": "香蕉叶巴斯马蒂酥油饭套餐",
 "Banana Leaf — Herbal Ponni White Rice": "香蕉叶 — 白米饭",
 "Banana Leaf — Basmati Ghee Rice": "香蕉叶 — 酥油饭",
 "The same beloved set, elevated with our signature ghee bagara rice tempered in pure ghee and whole spices.": "同样丰盛的套餐，升级为以纯酥油与整粒香料炒香的招牌酥油饭。",
 "Our classic South Indian meal served on banana leaf with three daily vegetables, tomato pappu, spinach pappu, sothy, rasam, papadam and tangy mango pickle.": "经典南印度餐点盛于香蕉叶上，配三款每日时蔬、番茄豆糊、菠菜豆糊、索提（Sothy）、罗望子汤（Rasam）、脆饼与酸辣芒果泡菜。",
 "Fried Chicken": "香炸鸡",
 "Chicken Curry": "咖喱鸡",
 "Golden, juicy chicken fried in our house-spiced marinade.": "秘制香料腌制，炸至金黄多汁。",
 "Homestyle curry simmered with warm spices and fresh curry leaves.": "南印度家常咖喱鸡——暖香香料与新鲜咖喱叶慢炖，鸡肉嫩滑入味。",
 "Mutton Dhalca": "扁豆炖羊肉",
 "Tender mutton simmered with lentils, vegetables and gentle spices.": "南印度经典达尔卡——嫩羊肉与扁豆、蔬菜及温和香料慢炖，浓稠暖心。",
 "Tawa Fried Prawns": "铁板香煎虾",
 "Plump prawns seared hot on the tawa with bold spices.": "饱满鲜虾铁板大火香煎，香料浓郁。",
 "Prawn Sothy": "索提奶汁虾",
 "Prawns folded through our gentle turmeric-milk sothy gravy.": "鲜虾融入柔和的姜黄奶汁索提咖喱——奶香温润，暖胃舒心。",
 "Tawa Fried Sotong": "铁板香煎鱿鱼",
 "Tender squid flash-seared on the tawa with bold spices.": "嫩鱿鱼铁板快煎，香料十足。",
 "Sotong Sambal": "叁巴鱿鱼",
 "Tender squid tossed in smoky house sambal.": "嫩鱿鱼裹上烟香自制叁巴。",
 "Fried Fish": "酥炸金目鲈",
 "Fish Sambal": "叁巴马鲛鱼",
 "Fish Curry": "咖喱马鲛鱼",
 "Boneless sea bass, marinated and fried till golden.": "无骨金目鲈腌制入味，炸至金黄。",
 "Tenggiri Vanjaram in our slow-simmered signature chili paste.": "马鲛鱼配慢炖招牌辣酱。",
 "Tenggiri Vanjaram simmered in a tangy South Indian fish curry.": "马鲛鱼炖入酸香南印度鱼咖喱。",
 "Nasi Lemak with Fried Chicken": "椰浆饭配香炸鸡",
 "Nasi Lemak with Chicken Sambal": "椰浆饭配叁巴鸡",
 "Nasi Lemak with Chicken Rendang": "椰浆饭配仁当鸡",
 "Nasi Lemak with Mutton Varuval": "椰浆饭配瓦鲁瓦尔羊肉",
 "Nasi Lemak with Mutton Masala": "椰浆饭配玛萨拉羊肉",
 "Nasi Lemak with Fried Prawns": "椰浆饭配香炸虾",
 "Nasi Lemak with Prawn Sambal": "椰浆饭配叁巴虾",
 "Fragrant coconut rice set with golden house-fried chicken.": "香浓椰浆饭，配金黄自制炸鸡。",
 "Fragrant coconut rice with chicken in our slow-simmered signature sambal.": "香浓椰浆饭，配慢炖招牌叁巴鸡。",
 "Fragrant coconut rice with rich, slow-cooked chicken rendang.": "香浓椰浆饭，配浓郁慢煮仁当鸡。",
 "Fragrant coconut rice with dry-roasted pepper-and-fennel mutton varuval.": "香浓椰浆饭，配黑椒茴香干炒羊肉。",
 "Fragrant coconut rice with slow-braised aromatic mutton masala.": "香浓椰浆饭，配慢炖香浓玛萨拉羊肉。",
 "Fragrant coconut rice with crisp golden fried prawns.": "香浓椰浆饭，配金黄香脆炸虾。",
 "Fragrant coconut rice with plump prawns in signature sambal.": "香浓椰浆饭，配招牌叁巴鲜虾。",
 "Rose Milk": "玫瑰奶（Bandung）",
 "Milo": "美禄 Milo",
 "data-item=\"Rose Milk (Hot)\"": "data-item=\"玫瑰奶（热）\"",
 "data-item=\"Rose Milk (Iced)\"": "data-item=\"玫瑰奶（冰）\"",
 "data-item=\"Milo (Hot)\"": "data-item=\"美禄（热）\"",
 "data-item=\"Milo (Iced)\"": "data-item=\"美禄（冰）\"",
 "Every drink in one place, hot or iced.": "所有饮品一览——热饮或冰饮。",
 "<span>= Chef Recommended</span>": "<span>= 主厨推荐</span>",
 "Chef Recommended": "主厨推荐",
 "from RM 12.90": "RM 12.90 起",
 "nasi lemak, traditional banana leaf with ghee rice, ala carte curries and more. Open Tue–Sun, 11am–10pm.": "椰浆饭、香蕉叶酥油饭套餐、单点咖喱等。周二至周日 11am–10pm 营业。",
 "Nasi lemak, traditional banana leaf, house curries and chai.": "椰浆饭、传统香蕉叶餐、自制咖喱与香料奶茶。",
 "— nasi lemak, traditional banana leaf with steamed or ghee rice, ala carte curries and chai.": "——椰浆饭、香蕉叶白饭或酥油饭套餐、单点咖喱与香料奶茶。",
 "nasi lemak with fried chicken, rendang and more, traditional banana leaf with steamed white rice or signature ghee rice, ala carte vegetarian and non-vegetarian dishes, chai and lassi.": "椰浆饭配炸鸡、仁当等，香蕉叶套餐配白米饭或招牌酥油饭，单点素食与荤食菜肴，香料奶茶与 Lassi。",
 "Premium boneless chicken, crisp outside and juicy inside.": "精选无骨鸡肉，外酥里嫩。",
 "Sodas": "气泡苏打",
 "(WhatsApp Only)": "（仅限 WhatsApp）",
 "Polichattu Fish": "喀拉拉香蕉叶烤鱼",
 "Whole seabass, wrapped and roasted in banana leaf": "整条金目鲈以香蕉叶包裹，抹上喀拉拉香料香烤——鱼肉鲜嫩，叶香渗入每一丝肌理",
 "Pink Guava Soda": "粉红番石榴苏打",
 "Blackcurrant Soda": "黑加仑苏打",
 "Mixed Berries Soda": "混合莓果苏打",
 "Orange Soda": "香橙苏打",
 "data-item=\"Pink Guava Soda\"": "data-item=\"粉红番石榴苏打\"",
 "data-item=\"Blackcurrant Soda\"": "data-item=\"黑加仑苏打\"",
 "data-item=\"Mixed Berries Soda\"": "data-item=\"混合莓果苏打\"",
 "data-item=\"Orange Soda\"": "data-item=\"香橙苏打\"",
 # ---- shared chrome ----
 "Skip to content": "跳转到正文",
 ">About<": ">关于我们<", ">Location<": ">位置<", ">Contact<": ">联系我们<",
 "View Menu": "查看菜单", ">Home</a>": ">首页</a>",
 ">Explore</h3>": ">探索</h3>", ">Hours</h3>": ">营业时间</h3>", ">Menu</a>": ">菜单</a>", ">Find us</a>": ">找到我们</a>",
 "Mon: Closed": "周一：休息", "Tue–Sun: 11 AM – 10 PM": "周二至周日 11 AM – 10 PM",
 "Monday: <span class=\"closed\">Closed</span>": "周一：<span class=\"closed\">休息</span>",
 "Tuesday – Sunday: 11:00 AM – 10:00 PM": "周二至周日 11:00 AM – 10:00 PM",
 "© 2026 Ishtaa Sdn. Bhd. All rights reserved.": "© 2026 Ishtaa Sdn. Bhd. 版权所有。",
 # ---- index head/meta ----
 "Ishtaa | South Indian Fusion Kitchen": "Ishtaa 南印度融合料理 | Bandar Mahkota Cheras",
 "Ishtaa — South Indian Fusion. Redefined.": "Ishtaa — 南印度融合料理，焕然一新",
 # ---- index body ----
 "Now open · Bandar Mahkota Cheras": "现已开业 · Bandar Mahkota Cheras",
 "<span class=\"seg\">South Indian Fusion</span><br><span class=\"seg gold\">Redefined.</span>": "<span class=\"seg\">南印度融合料理</span><br><span class=\"seg gold\">焕然一新。</span>",
 "Where the kitchens of South India meet the flavours of Malaysia": "当南印度的厨房遇上马来西亚的风味",
 "Ishtaa's story": "Ishtaa 的故事",
 "South Indian cooking like you have never tasted before": "道地南印度风味，全新演绎",
 "<strong>Ishtaa</strong> brings you the rich, comforting tastes of South Indian food, made for the modern world, and made in Malaysia.": "<strong>Ishtaa</strong> 为您带来浓郁而暖心的南印度风味——为现代味蕾重塑，在马来西亚落地生根。",
 "Traditional banana leaf and time-tested family recipes from South India's great food regions, blended with the flavours we grew up around here: sambal, rendang, nasi lemak. In our kitchen, fresh hand-ground spices and slow-cooking secrets bring out deep, smoky, vibrant flavours that burst in every bite.": "传统香蕉叶饭与源自南印度美食之乡、代代相传的家传食谱，融合我们从小熟悉的本地风味：叁巴、仁当、椰浆饭。在我们的厨房里，现磨香料与慢火烹调的秘诀，让每一口都迸发出浓郁、烟熏、鲜活的滋味。",
 "This is not South Indian food <em>or</em> Malaysian food. It's both, on one plate. That's the fusion.": "这不是南印度菜<em>或</em>马来西亚菜，而是两者同盘共舞——这才是融合的真谛。",
 "Ishtaa favourites": "招牌推荐", "We recommend": "我们的推荐",
 "See the full menu →": "查看完整菜单 →",
 "In the heart of Bandar Mahkota Cheras": "位于 Bandar Mahkota Cheras 中心",
 ">Address</h3>": ">地址</h3>", ">Opening hours</h3>": ">营业时间</h3>", ">Get directions</h3>": ">导航前往</h3>",
 "Contact &amp; reservations": "联系与订位",
 "Open in Waze": "Waze 导航", "Open in Google Maps": "Google 地图导航", "Open in Apple Maps": "Apple 地图导航",
 "Walk-ins are always welcome.": "无需预约直接光临，同样欢迎。",
 "Map showing the location of Ishtaa restaurant in Bandar Mahkota Cheras": "Ishtaa 餐厅位置地图（Bandar Mahkota Cheras）",
 ">Questions<": ">常见问题<", "Frequently asked": "常见问题",
 "What kind of food does Ishtaa serve?": "Ishtaa 提供什么样的美食？",
 "South Indian fusion: South Indian tradition meets Malaysian flavours. Nasi lemak with fried chicken and rendang, traditional banana leaf with steamed or ghee rice, ala carte dishes, chai and lassi.": "南印度融合料理——南印度传统遇上马来西亚风味。椰浆饭配炸鸡与仁当，香蕉叶套餐配白饭或酥油饭，单点菜肴，香料奶茶与拉西。",
 "When is Ishtaa open?": "Ishtaa 的营业时间是？",
 "We're open Tuesday to Sunday, 11 AM to 10 PM, and closed on Mondays.": "我们的营业时间为周二至周日上午 11 时至晚上 10 时，周一休息。",
 "Can I book a table?": "可以订位吗？", "Can I book a table at Ishtaa?": "可以在 Ishtaa 订位吗？",
 "Yes. Call us on <a href=\"tel:+60326020408\">+60 3-2602 0408</a> to reserve a table. Walk-ins are always welcome.": "可以。请致电 <a href=\"tel:+60326020408\">+60 3-2602 0408</a> 订位。无需预约直接光临，同样欢迎。",
 "Do you offer takeaway or delivery?": "提供外带或外送吗？", "Does Ishtaa offer takeaway or delivery?": "Ishtaa 提供外带或外送吗？",
 "Takeaway is available. Delivery through the major apps is planned, and this page will be updated the moment it's live.": "提供外带服务。主流外送平台正在筹备中，上线后本页将第一时间更新。",
 # ---- menu head/meta ----
 "Menu — Ishtaa | South Indian Fusion Kitchen, Bandar Mahkota Cheras": "菜单 — Ishtaa | 南印度融合餐厅 · Bandar Mahkota Cheras",
 "The full Ishtaa menu: nasi lemak with varuval and rendang, signature ghee rice, traditional banana leaf, vegetarian and non-vegetarian ala carte, desserts, chai and lassi. Prices in RM. Bandar Mahkota Cheras, Selangor.": "Ishtaa 完整菜单：椰浆饭配 Varuval 与仁当、招牌酥油饭、传统香蕉叶饭、素食与荤食单点、甜品、香料奶茶与 Lassi。价格以马币计。Bandar Mahkota Cheras, Selangor。",
 "Ishtaa Menu — South Indian × Malaysian": "Ishtaa 菜单 — 南印度 × 马来西亚",
 "Nasi lemak, banana leaf, signature ghee rice, chai. South Indian fusion in Cheras.": "椰浆饭、香蕉叶饭、招牌酥油饭、香料奶茶。Cheras 的南印度融合料理。",
 # ---- menu body ----
 ">Menu</h1>": ">菜单</h1>",
 "South Indian tradition, Malaysian soul.": "南印度传统，马来西亚灵魂。",
 "Search dishes or drinks": "搜索菜品或饮品",
 "aria-label=\"Search the menu\"": "aria-label=\"搜索菜单\"",
 "aria-label=\"Clear search\"": "aria-label=\"清除搜索\"",
 "Nothing on the menu matches that. Try another word, like &ldquo;chicken&rdquo; or &ldquo;rice&rdquo;.": "没有找到相关菜品——换个词试试，比如 chicken 或 rice。",
 # New recovery copy: owner/native-language review pending.
 "No matches with &ldquo;Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "已选择“仅素食”，没有匹配结果。清除饮食筛选即可查看匹配的菜品或饮品。",
 "No matches with &ldquo;Non-Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "已选择“仅荤食”，没有匹配结果。清除饮食筛选即可查看匹配的菜品或饮品。",
 "Clear dietary filter": "清除饮食筛选",
 "All prices in RM · Tap ADD on any dish to estimate your bill. Nothing is ordered or paid online.": "所有价格以马币（RM）计 · 点击菜品上的「加入」估算账单——本网站不提供在线点餐或付款。",
 "Veg only": "仅素食", "Non-Veg only": "仅荤食",
 "Traditional Banana Leaf": "传统香蕉叶饭",
 "<h2>Eggs</h2>": "<h2>蛋类</h2>", ">Eggs <span": ">蛋类 <span",
 "Non-Vegetarian Ala Carte": "荤食单点", "Vegetarian Ala Carte": "素食单点",
 "Non-Veg Ala Carte": "荤食单点",
 "Desserts": "甜品", "Beverages": "饮品",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber, tailored with your selection.": "香浓椰浆饭，配传统叁巴酱、香脆江鱼仔、花生与黄瓜——按您的选择搭配。",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber.": "香浓椰浆饭，配传统叁巴酱、香脆江鱼仔、花生与黄瓜。",
 "Exactly what you think they are. Just cooked exceptionally well.": "简单食材，不简单的手艺。",
 "Traditional vegetarian sides and slow-simmered dhal.": "经典南印度素菜。",
 "Premium meat and seafood side portions to share.": "优质肉类与海鲜，适合共享。",
 "Sweet traditional finishes.": "传统甜蜜收尾。",
 "Fragrant coconut rice with house sambal, crisp anchovies, roasted peanuts, cucumber, and your egg your way, golden boiled or sunny side up. The timeless original.": "椰香四溢的米饭，淋上自家慢熬的浓郁叁巴酱，配金黄酥脆的江鱼仔、烤得喷香的花生、清爽黄瓜，再搭上一颗水煮蛋或流心荷包蛋——这一盘，是马来西亚人从小吃到大的味道。",
 "Slow-cooked with fresh mint, coriander and green chilies, made rich with cashew and creamy yogurt.": "新鲜薄荷与香菜的清香，遇上青辣椒的微辛，腰果与酸奶慢熬出丝绒般的浓稠酱汁——一口入魂的绿意盎然。",
 "Tangy, slow-simmered signature chili paste.": "酸香撩人的招牌慢熬辣酱，层层渗透鸡肉肌理——一口下去，胃口全开。",
 "Dry-fried in rich, deeply spiced local aromatics.": "以浓郁本地香料干炒，香气四溢。",
 "Slow-braised mutton in a rich, deeply aromatic house masala.": "慢炖羊肉，配浓郁香浓的自制玛萨拉。",
 "Dry-roasted mutton with black pepper, fennel and fresh curry leaves.": "黑胡椒、茴香与新鲜咖喱叶干烧羊肉。",
 "Plump prawns folded through our slow-simmered signature chili paste.": "饱满鲜虾裹上慢熬招牌辣酱。",
 "Soft steamed white rice, the traditional base, mixed by hand with each curry in turn so every flavour comes through clean.": "松软的白米饭，最传统的主角——用手与每一道咖喱拌匀，让每种风味都清晰分明。",
 "Punchy scrambled eggs with onion, green chili and fresh coriander.": "洋葱、青辣椒与香菜炒蛋，风味十足。",
 "Fluffy omelette laced with green chili, onion and warm spices.": "松软煎蛋卷，缀以青辣椒、洋葱与暖香香料。",
 "Simple, golden and done exactly right.": "简单金黄，火候恰到好处。",
 "Comforting toor dhal simmered down with ripe tomatoes and garlic.": "熟番茄与蒜香慢炖的暖心豆糊。",
 "Slow-cooked dhal folded through fresh spinach.": "新鲜菠菜慢煮豆糊。",
 "Gentle cow's milk gravy with turmeric and shallots: mild, warming and soothing.": "姜黄与小葱头熬入香浓牛奶浓汁——Ishtaa 独家秘方，温和暖胃。",
 "Fiery-sour pepper and tamarind broth; the great South Indian restorative.": "香辣酸爽的黑胡椒罗望子汤——南印度的醒神良方。",
 "Soft cottage cheese cubes in a spiced, silky masala.": "嫩滑芝士块裹上香浓丝滑玛萨拉。",
 "Crisp golden tofu glazed in smoky house sambal.": "金黄酥豆腐，翻炒入烟熏叁巴酱。",
 "Crackling spiced fritters, dangerously snackable.": "金黄酥炸蛇瓜——一口接一口停不下来。",
 "Premium boneless preparation": "精选去骨嫩鸡",
 "Traditional pudding of gently simmering milk, infused with green cardamom, saffron threads and golden-roasted cashews.": "文火慢炖的传统奶布丁，融入绿豆蔻、藏红花与金黄烤腰果。",
 "Slow-simmered milk pudding with cardamom, saffron and roasted cashews.": "慢炖传统奶布丁，配豆蔻、藏红花与烤腰果。",
 "Melt-in-your-mouth semolina confection enriched with pure saffron ghee, plump sultanas, and toasted cashews.": "入口即化的粗麦甜点，添入藏红花酥油、饱满葡萄干与烤腰果。",
 "Aromatic semolina confection with saffron ghee, sultanas and toasted cashews.": "香浓粗麦甜点，配藏红花酥油、葡萄干与烤腰果。",
 "Styled for photography. Actual dish presentation may vary from the image shown.": "图片仅供参考，实际菜品以餐厅出品为准。",
 "MENU</button>": "菜单</button>",
 "0 items · RM 0.00": "0 项 · RM 0.00",
 "View estimate ▴": "查看账单 ▴",
 ">Subtotal<": ">小计<",
 "Service charge (10%)": "服务费 (10%)",
 "Service tax / SST (6%)": "服务税 / SST (6%)",
 "Takeaway (RM 2 per bill)": "外带（每单 RM 2）",
 "Estimated total": "预计总额",
 "This is an estimate only, to help you plan your order. No payment is taken online. Final charges follow your printed bill; applicable taxes and charges may vary.": "此金额仅供点餐参考——不涉及任何在线支付。实际金额以打印账单为准，税费可能有所调整。",
 ">Clear all<": ">清空<",
 "Green Chicken Masala": "青香料玛萨拉鸡",
 "Chicken Sambal": "叁巴鸡",
 "Chicken Varuval": "鸡肉瓦鲁瓦尔",
 "Mutton Masala": "羊肉玛萨拉",
 "Mutton Chukka": "羊肉丘卡",
 "Prawn Sambal": "叁巴虾",
 "Egg Bhurji": "印度炒蛋",
 "Masala Omelette": "香料煎蛋卷",
 "Plain Omelette": "原味煎蛋卷",
 "Tomato Pappu (Tomato Dhal)": "番茄豆糊",
 "Tomato Pappu": "番茄豆糊",
 "Palak Pappu (Spinach Dhal)": "菠菜豆糊",
 "Palak Pappu": "菠菜豆糊",
 "Paneer Masala": "芝士玛萨拉",
 "Tofu Sambal": "叁巴豆腐",
 "Deep Fried Snake Gourd": "酥炸蛇瓜",
 "Apricot Delight": "杏子甜心",
 "Our signature masterpiece. Velvety layers of lush, slow-simmered apricot compote, delicate sponge cake, and chilled, cloud-like cream.": "招牌杰作。层层丝滑：慢熬杏子果酱、松软蛋糕与冰凉绵密如云的奶油。",
 "Velvety layers of slow-simmered apricot compote, sponge cake and chilled cream.": "层层丝滑的慢熬杏子果酱、松软蛋糕与冰凉奶油。",
 "Payasam": "传统奶布丁（Payasam）",
 "Kesari": "粗麦甜点（Kesari）",
 "Ala Carte Rice": "单点米饭",
 "Herbal Ponni White Rice": "草本粳米白饭",
 "Basmati Ghee Rice": "巴斯马蒂酥油饭",
 "Rice on its own, to pair with any curry from the menu.": "单点米饭，可搭配菜单上任何咖喱。",
 "Ponni rice steamed with gentle herbs. Light and fragrant, made to soak up curry.": "以温和香草蒸制的粳米饭，清香松软，最适合吸收咖喱汤汁。",
 "Long-grain basmati tossed in ghee with whole spices and golden fried onion.": "长粒巴斯马蒂米以酥油翻炒，加入整粒香料与金黄炸洋葱。",
 "Available soon": "即将供应",
 "Mango Soda": "芒果苏打",
 "Plain Butter Cake": "原味牛油蛋糕",
 "Soft, buttery and gently golden at the edges. Simple, comforting, and very good alongside a hot chai.": "口感松软的牛油蛋糕，边缘微微金黄。简单而温暖，配一杯热奶茶最合适。",
 "Soft buttery cake with a fine crumb and a lightly golden crust.": "质地细腻的牛油蛋糕，表层微微金黄。",
 "Masala Chai": "香料奶茶",
 "Ginger Chai": "姜奶茶",
 "Cardamom Chai": "豆蔻奶茶",
 "Honey Lemon Black Chai": "蜂蜜柠檬纯奶茶",
 "Black Chai": "纯奶茶",
 "Lemon Chai": "柠檬奶茶",
 "Chai": "奶茶",
 "Black Coffee": "黑咖啡",
 "Salt / Sweet Lassi": "咸拉西 / 甜拉西",
 "Mango Lassi": "芒果拉西",
 "\"name\": \"Masala Chai\"": "\"name\": \"香料奶茶\"",
 "\"name\": \"Chai\"": "\"name\": \"奶茶\"",
 "\"name\": \"Mango Lassi\"": "\"name\": \"芒果拉西\"",
 "Classic Nasi Lemak": "经典椰浆饭",
 "Sulaiman Black Chai": "苏莱曼黑茶",
 "Bru Coffee": "Bru 咖啡",
 "Nescafe": "雀巢咖啡 Nescafé",
 "Fresh Milk": "鲜牛奶",
 "data-item=\"Chai (Hot)\"": "data-item=\"奶茶（热）\"",
 "Water": "饮用水",
 "data-item=\"Water (Hot)\"": "data-item=\"饮用水（热）\"",
 "data-item=\"Water (Iced)\"": "data-item=\"饮用水（冰）\"",
 "data-item=\"Chai (Iced)\"": "data-item=\"奶茶（冰）\"",
 "data-item=\"Masala Chai (Iced)\"": "data-item=\"香料奶茶（冰）\"",
 "data-item=\"Ginger Chai (Iced)\"": "data-item=\"姜奶茶（冰）\"",
 "data-item=\"Cardamom Chai (Iced)\"": "data-item=\"豆蔻奶茶（冰）\"",
 "data-item=\"Black Chai (Iced)\"": "data-item=\"纯奶茶（冰）\"",
 "data-item=\"Sulaiman Black Chai (Iced)\"": "data-item=\"苏莱曼黑茶（冰）\"",
 "data-item=\"Lemon Chai (Hot)\"": "data-item=\"柠檬奶茶（热）\"",
 "All milk based beverages are made from Fresh Milk.": "所有奶类饮品均使用鲜牛奶制作。",
 "data-item=\"Masala Chai (Hot)\"": "data-item=\"香料奶茶（热）\"",
 "data-item=\"Ginger Chai (Hot)\"": "data-item=\"姜奶茶（热）\"",
 "data-item=\"Cardamom Chai (Hot)\"": "data-item=\"豆蔻奶茶（热）\"",
 "data-item=\"Black Chai (Hot)\"": "data-item=\"纯奶茶（热）\"",
 "data-item=\"Honey Lemon Black Chai (Hot)\"": "data-item=\"蜂蜜柠檬纯奶茶（热）\"",
 "data-item=\"Honey Lemon Black Chai (Iced)\"": "data-item=\"蜂蜜柠檬纯奶茶（冰）\"",
 "data-item=\"Sulaiman Black Chai (Hot)\"": "data-item=\"苏莱曼黑茶（热）\"",
 "data-item=\"Lemon Chai (Iced)\"": "data-item=\"柠檬奶茶（冰）\"",
 "data-item=\"Bru Coffee (Hot)\"": "data-item=\"Bru 咖啡（热）\"",
 "data-item=\"Bru Coffee (Iced)\"": "data-item=\"Bru 咖啡（冰）\"",
 "data-item=\"Black Coffee (Hot)\"": "data-item=\"黑咖啡（热）\"",
 "data-item=\"Black Coffee (Iced)\"": "data-item=\"黑咖啡（冰）\"",
 "data-item=\"Nescafe (Hot)\"": "data-item=\"雀巢咖啡（热）\"",
 "data-item=\"Nescafe (Iced)\"": "data-item=\"雀巢咖啡（冰）\"",
 "data-item=\"Lassi (Salt/Sweet)\"": "data-item=\"拉西（咸/甜）\"",
 "data-item=\"Mango Lassi\"": "data-item=\"芒果拉西\"",
 "data-item=\"Fresh Milk (Hot)\"": "data-item=\"鲜牛奶（热）\"",
 "data-item=\"Fresh Milk (Iced)\"": "data-item=\"鲜牛奶（冰）\"",
 "Your thoughts help us serve you better:": "您的宝贵意见，让我们做得更好：",
 "aria-label=\"Ishtaa — Home\"": "aria-label=\"Ishtaa — 首页\"",
 "Chicken 65": "鸡肉 65",
 "Sothy": "索提（Sothy）",
 "Rasam": "罗望子汤（Rasam）",
 # ---- October menu refresh ----
 "Chai &amp; Tea": "奶茶与茶饮",
 "Coffee &amp; Milk": "咖啡与奶饮",
 "Lassi, Juice &amp; Water": "拉西、果汁与饮用水",
 "<span>Hot</span>": "<span>热</span>",
 "<span>Iced</span>": "<span>冰</span>",
 "<span class=\"variant-fixed\">Iced</span>": "<span class=\"variant-fixed\">冰饮</span>",
 "<span>Orange</span>": "<span>橙子</span>",
 "<span>Carrot</span>": "<span>胡萝卜</span>",
 "<legend class=\"sr-only\">Temperature</legend>": "<legend class=\"sr-only\">温度</legend>",
 "<legend class=\"sr-only\">Flavour</legend>": "<legend class=\"sr-only\">口味</legend>",
 "\"name\": \"Hot\"": "\"name\": \"热\"",
 "\"name\": \"Iced\"": "\"name\": \"冰\"",
 "\"name\": \"Orange\"": "\"name\": \"橙子\"",
 "\"name\": \"Carrot\"": "\"name\": \"胡萝卜\"",
 "Fresh Juice": "鲜果汁",
 "Fresh Juices": "鲜果汁",
 "Berries Lassi": "莓果拉西",
 "Triple 3 Mocktail": "Triple 3 无酒精特调",
 "data-item=\"Fresh Juices Orange\"": "data-item=\"鲜榨橙汁\"",
 "data-item=\"Fresh Juices Carrot\"": "data-item=\"鲜榨胡萝卜汁\"",
 "Evening Specials": "晚间特供",
 "Tea Time Snacks": "下午茶点心",
 "Idiyappam": "印度米线（Idiyappam）",
 "Medu Vada": "炸扁豆圈（Medu Vada）",
 "Potato Curry Puff": "土豆咖喱角",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries.": "手工压制的细米线，现蒸松软，配三款招牌咖喱。",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries. Served from 6 pm.": "手工压制的细米线，现蒸松软，配三款招牌咖喱。晚上6点起供应。",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping.": "外酥内软的扁豆炸圈，配三款招牌咖喱蘸食。",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping. Served from 6 pm.": "外酥内软的扁豆炸圈，配三款招牌咖喱蘸食。晚上6点起供应。",
 "Flaky golden pastry folded around a gently spiced potato filling.": "金黄酥脆的酥皮，包裹微香辛的土豆馅。",
 "Flaky golden pastry folded around a gently spiced potato filling. Served 3 to 6 pm.": "金黄酥脆的酥皮，包裹微香辛的土豆馅。下午3点至6点供应。",
 "South Indian tiffin favourites, made fresh for the evening.": "南印度经典小食，晚间现做。",
 "Small bites for the afternoon, best with a hot chai.": "下午小点，配一杯热奶茶最好。",
 "<span class=\"when-off\">From 4 pm</span>": "<span class=\"when-off\">下午4点起</span>",
 "<span class=\"when-off\">From 6 pm</span>": "<span class=\"when-off\">晚上6点起</span>",
 "<span class=\"when-off\">3 to 6 pm</span>": "<span class=\"when-off\">下午3点至6点</span>",
 "<span class=\"when-on\" hidden>Serving now</span>": "<span class=\"when-on\" hidden>现正供应</span>",
 "Takeaway: RM 2.00 per bill.": "外带：每单 RM 2.00。",
 "No service charge or SST on any of our prices.": "所有价格均不收取服务费或 SST。",
},
"ja": {
 # ---- Round G: menu restructure ----
 "Banana Leaf with Herbal Ponni White Rice": "バナナリーフ（ハーブポンニ白ごはん）",
 "Banana Leaf with Basmati Ghee Rice": "バナナリーフ（バスマティ・ギーライス）",
 "Banana Leaf — Herbal Ponni White Rice": "バナナリーフ — 白ごはん",
 "Banana Leaf — Basmati Ghee Rice": "バナナリーフ — ギーライス",
 "The same beloved set, elevated with our signature ghee bagara rice tempered in pure ghee and whole spices.": "おなじみのセットを、ピュアギーとホールスパイスで香り高く仕上げた名物ギーライスで。",
 "Our classic South Indian meal served on banana leaf with three daily vegetables, tomato pappu, spinach pappu, sothy, rasam, papadam and tangy mango pickle.": "三種の日替わり野菜、トマトパップ（トマトダル）、パラックパップ（ほうれん草ダル）、ソティ（ターメリックとミルクのやさしいグレービー）、ラッサム（酸味の効いたスパイススープ）、パパド（豆の薄焼きせんべい）、マンゴーピクルス（マンゴーの漬物）を添えた伝統の南インド定食。",
 "Fried Chicken": "フライドチキン",
 "Chicken Curry": "チキンカレー",
 "Golden, juicy chicken fried in our house-spiced marinade.": "自家製スパイスに漬け込み、黄金色にジューシーに揚げました。",
 "Homestyle curry simmered with warm spices and fresh curry leaves.": "温かみのあるスパイスとカレーリーフで煮込んだ家庭式カレー。",
 "Mutton Dhalca": "マトンダルチャ",
 "Tender mutton simmered with lentils, vegetables and gentle spices.": "柔らかなマトンを豆と野菜、やさしいスパイスで煮込みました。",
 "Tawa Fried Prawns": "エビのタワフライ",
 "Plump prawns seared hot on the tawa with bold spices.": "ぷりぷりのエビを鉄板で豪快にスパイス焼きに。",
 "Prawn Sothy": "エビのソティ",
 "Prawns folded through our gentle turmeric-milk sothy gravy.": "エビをターメリックミルクのやさしいソティグレービーで。",
 "Tawa Fried Sotong": "イカのタワフライ",
 "Tender squid flash-seared on the tawa with bold spices.": "柔らかいイカを鉄板でスパイシーにさっと焼き上げました。",
 "Sotong Sambal": "イカのサンバル",
 "Tender squid tossed in smoky house sambal.": "柔らかいイカをスモーキーな自家製サンバルで和えました。",
 "Fried Fish": "フライドフィッシュ",
 "Fish Sambal": "魚のサンバル",
 "Fish Curry": "フィッシュカレー",
 "Boneless sea bass, marinated and fried till golden.": "骨なしのスズキをマリネし、黄金色に揚げました。",
 "Tenggiri Vanjaram in our slow-simmered signature chili paste.": "サワラを、じっくり煮込んだ自家製チリペーストで。",
 "Tenggiri Vanjaram simmered in a tangy South Indian fish curry.": "サワラを酸味豊かな南インドのフィッシュカレーで煮込みました。",
 "Nasi Lemak with Fried Chicken": "ナシレマ（フライドチキン）",
 "Nasi Lemak with Chicken Sambal": "ナシレマ（サンバルチキン）",
 "Nasi Lemak with Chicken Rendang": "ナシレマ（チキンルンダン）",
 "Nasi Lemak with Mutton Varuval": "ナシレマ（マトンヴァルヴァル）",
 "Nasi Lemak with Mutton Masala": "ナシレマ（マトンマサラ）",
 "Nasi Lemak with Fried Prawns": "ナシレマ（エビフライ）",
 "Nasi Lemak with Prawn Sambal": "ナシレマ（エビサンバル）",
 "Fragrant coconut rice set with golden house-fried chicken.": "香り高いココナッツライスに自家製フライドチキンを添えて。",
 "Fragrant coconut rice with chicken in our slow-simmered signature sambal.": "香り高いココナッツライスに、じっくり煮込んだサンバルチキンを。",
 "Fragrant coconut rice with rich, slow-cooked chicken rendang.": "香り高いココナッツライスに、コク深いチキンルンダンを。",
 "Fragrant coconut rice with dry-roasted pepper-and-fennel mutton varuval.": "香り高いココナッツライスに、ペッパーとフェンネルのマトンヴァルヴァルを。",
 "Fragrant coconut rice with slow-braised aromatic mutton masala.": "香り高いココナッツライスに、香り豊かなマトンマサラを。",
 "Fragrant coconut rice with crisp golden fried prawns.": "香り高いココナッツライスに、カリッと揚げたエビを。",
 "Fragrant coconut rice with plump prawns in signature sambal.": "香り高いココナッツライスに、サンバルで和えたぷりぷりエビを。",
 "Rose Milk": "ローズミルク",
 "Milo": "ミロ",
 "data-item=\"Rose Milk (Hot)\"": "data-item=\"ローズミルク（ホット）\"",
 "data-item=\"Rose Milk (Iced)\"": "data-item=\"ローズミルク（アイス）\"",
 "data-item=\"Milo (Hot)\"": "data-item=\"ミロ（ホット）\"",
 "data-item=\"Milo (Iced)\"": "data-item=\"ミロ（アイス）\"",
 "Every drink in one place, hot or iced.": "すべてのドリンクをひとつに——ホットでもアイスでも。",
 "<span>= Chef Recommended</span>": "<span>= シェフのおすすめ</span>",
 "Chef Recommended": "シェフのおすすめ",
 "from RM 12.90": "RM 12.90〜",
 "nasi lemak, traditional banana leaf with ghee rice, ala carte curries and more. Open Tue–Sun, 11am–10pm.": "ナシレマ、バナナリーフのギーライス定食、アラカルトカレーなど。火〜日 11時〜22時営業。",
 "Nasi lemak, traditional banana leaf, house curries and chai.": "ナシレマ、伝統のバナナリーフ定食、自家製カレーとチャイ。",
 "— nasi lemak, traditional banana leaf with steamed or ghee rice, ala carte curries and chai.": "——ナシレマ、白ごはんまたはギーライスのバナナリーフ定食、アラカルトカレー、チャイ。",
 "nasi lemak with fried chicken, rendang and more, traditional banana leaf with steamed white rice or signature ghee rice, ala carte vegetarian and non-vegetarian dishes, chai and lassi.": "フライドチキンやルンダンのナシレマ、白ごはんまたは名物ギーライスのバナナリーフ定食、ベジ・ノンベジのアラカルト、チャイとラッシー。",
 "Premium boneless chicken, crisp outside and juicy inside.": "上質な骨なしチキンを外はカリッと、中はジューシーに。",
 "Sodas": "ソーダ",
 "(WhatsApp Only)": "（WhatsAppのみ）",
 "Polichattu Fish": "ポリチャットゥフィッシュ",
 "Whole seabass, wrapped and roasted in banana leaf": "スズキを一尾まるごと、バナナリーフに包んで焦がし焼きに",
 "Pink Guava Soda": "ピンクグアバソーダ",
 "Blackcurrant Soda": "カシスソーダ",
 "Mixed Berries Soda": "ミックスベリーソーダ",
 "Orange Soda": "オレンジソーダ",
 "data-item=\"Pink Guava Soda\"": "data-item=\"ピンクグアバソーダ\"",
 "data-item=\"Blackcurrant Soda\"": "data-item=\"カシスソーダ\"",
 "data-item=\"Mixed Berries Soda\"": "data-item=\"ミックスベリーソーダ\"",
 "data-item=\"Orange Soda\"": "data-item=\"オレンジソーダ\"",
 "Skip to content": "本文へスキップ",
 ">About<": ">私たちについて<", ">Location<": ">アクセス<", ">Contact<": ">連絡先<",
 "View Menu": "メニューを見る", ">Home</a>": ">ホーム</a>",
 ">Explore</h3>": ">クイックリンク</h3>", ">Hours</h3>": ">営業時間</h3>", ">Menu</a>": ">メニュー</a>", ">Find us</a>": ">アクセス</a>",
 "Mon: Closed": "月曜：定休", "Tue–Sun: 11 AM – 10 PM": "火〜日 11 AM – 10 PM",
 "Monday: <span class=\"closed\">Closed</span>": "月曜日：<span class=\"closed\">定休日</span>",
 "Tuesday – Sunday: 11:00 AM – 10:00 PM": "火曜日〜日曜日：11:00 AM – 10:00 PM",
 "© 2026 Ishtaa Sdn. Bhd. All rights reserved.": "© 2026 Ishtaa Sdn. Bhd. All rights reserved.",
 "Ishtaa — South Indian Fusion. Redefined.": "Ishtaa — 南インドフュージョン、新しい定義。",
 "Now open · Bandar Mahkota Cheras": "オープンしました · Bandar Mahkota Cheras",
 "<span class=\"seg\">South Indian Fusion</span><br><span class=\"seg gold\">Redefined.</span>": "<span class=\"seg\">南インドフュージョンを、</span><br><span class=\"seg gold\">再定義。</span>",
 "Where the kitchens of South India meet the flavours of Malaysia": "南インドの厨房と、マレーシアの味わいが出会う場所",
 "Ishtaa's story": "Ishtaaの物語",
 "South Indian cooking like you have never tasted before": "まだ見ぬ、新たなる南インド料理の世界へ",
 "<strong>Ishtaa</strong> brings you the rich, comforting tastes of South Indian food, made for the modern world, and made in Malaysia.": "<strong>Ishtaa</strong>（イシュタ）は、南インドの豊かで心温まる伝統の味わいを、現代のマレーシアの感性で美しく再構築してお届けします。",
 "Traditional banana leaf and time-tested family recipes from South India's great food regions, blended with the flavours we grew up around here: sambal, rendang, nasi lemak. In our kitchen, fresh hand-ground spices and slow-cooking secrets bring out deep, smoky, vibrant flavours that burst in every bite.": "南インド全域に伝わる素朴な家庭のレシピと、伝統的なバナナリーフ・ミールス。その確かな土台の上に、この土地で古くから愛されてきたサンバル、ルンダン、ナシレマクの奥深い味わいを、調和を乱すことなく幾重にも重ね合わせました。店内で挽く新鮮なスパイスの香りと、じっくり煮込む伝統の技法が、ひと口ごとに深く、香ばしく、鮮烈な余韻を残します。",
 "This is not South Indian food <em>or</em> Malaysian food. It's both, on one plate. That's the fusion.": "南インド料理<em>か</em>、マレーシア料理か——そんな二分法はありません。一つの皿の上で美しく響き合う、二つの至高の世界。それがIshtaaのフュージョンの真髄です。",
 "Ishtaa favourites": "看板メニュー", "We recommend": "おすすめ",
 "See the full menu →": "フルメニューを見る →",
 "In the heart of Bandar Mahkota Cheras": "Bandar Mahkota Cherasの中心に",
 ">Address</h3>": ">住所</h3>", ">Opening hours</h3>": ">営業時間</h3>", ">Get directions</h3>": ">アクセス</h3>",
 "Contact &amp; reservations": "ご予約・お問い合わせ",
 "Open in Waze": "Wazeで開く", "Open in Google Maps": "Googleマップで開く", "Open in Apple Maps": "Appleマップで開く",
 "Walk-ins are always welcome.": "ご予約なしでのご来店も大歓迎です。",
 "Map showing the location of Ishtaa restaurant in Bandar Mahkota Cheras": "Ishtaaレストランの位置を示す地図（Bandar Mahkota Cheras）",
 ">Questions<": ">ご質問<", "Frequently asked": "よくある質問",
 "What kind of food does Ishtaa serve?": "Ishtaaではどんな料理が楽しめますか？",
 "South Indian fusion: South Indian tradition meets Malaysian flavours. Nasi lemak with fried chicken and rendang, traditional banana leaf with steamed or ghee rice, ala carte dishes, chai and lassi.": "南インドフュージョン料理をご提供しています。南インドの伝統とマレーシアの味覚の融合をテーマに、フライドチキンやルンダンを添えたナシレマク、白ご飯またはギーライスを選べる本格バナナリーフ・ミールス、多彩な単品料理、チャイやラッシーにいたるまで取り揃えております。",
 "When is Ishtaa open?": "営業時間を教えてください。",
 "We're open Tuesday to Sunday, 11 AM to 10 PM, and closed on Mondays.": "営業時間は火曜日から日曜日の午前11時から午後10時まで、月曜日は定休日です。",
 "Can I book a table?": "テーブルの予約はできますか？", "Can I book a table at Ishtaa?": "Ishtaaでテーブルの予約はできますか？",
 "Yes. Call us on <a href=\"tel:+60326020408\">+60 3-2602 0408</a> to reserve a table. Walk-ins are always welcome.": "はい。ご予約は <a href=\"tel:+60326020408\">+60 3-2602 0408</a> までお電話ください。ご予約なしでのご来店も大歓迎です。",
 "Do you offer takeaway or delivery?": "テイクアウトやデリバリーはありますか？", "Does Ishtaa offer takeaway or delivery?": "Ishtaaにテイクアウトやデリバリーはありますか？",
 "Takeaway is available. Delivery through the major apps is planned, and this page will be updated the moment it's live.": "お持ち帰り（テイクアウト）をご利用いただけます。デリバリーアプリによる配送も準備中で、開始次第このページでお知らせいたします。",
 "Menu — Ishtaa | South Indian Fusion Kitchen, Bandar Mahkota Cheras": "メニュー — Ishtaa | 南インドフュージョンキッチン",
 "The full Ishtaa menu: nasi lemak with varuval and rendang, signature ghee rice, traditional banana leaf, vegetarian and non-vegetarian ala carte, desserts, chai and lassi. Prices in RM. Bandar Mahkota Cheras, Selangor.": "Ishtaaのフルメニュー：ヴァルヴァルやルンダンのナシレマク、特製ギーライス、伝統のバナナリーフ、ベジ・ノンベジ単品、デザート、チャイとラッシー。価格はRM表記。Bandar Mahkota Cheras, Selangor。",
 "Ishtaa Menu — South Indian × Malaysian": "Ishtaaメニュー — 南インド × マレーシア",
 "Nasi lemak, banana leaf, signature ghee rice, chai. South Indian fusion in Cheras.": "ナシレマク、バナナリーフ、ギーライス、チャイ。Cherasの南インドフュージョン。",
 ">Menu</h1>": ">メニュー</h1>",
 "South Indian tradition, Malaysian soul.": "南インドの伝統、マレーシアの魂。",
 "Search dishes or drinks": "メニュー名や食材で検索",
 "aria-label=\"Search the menu\"": "aria-label=\"メニューを検索\"",
 "aria-label=\"Clear search\"": "aria-label=\"検索をクリア\"",
 "Nothing on the menu matches that. Try another word, like &ldquo;chicken&rdquo; or &ldquo;rice&rdquo;.": "検索結果が見つかりませんでした。「チキン」や「ライス」など、別のキーワードで検索してみてください。",
 # New recovery copy: owner/native-language review pending.
 "No matches with &ldquo;Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "「ベジのみ」が選択されているため、該当するメニューがありません。食事フィルターを解除すると、検索に一致する料理や飲み物が表示されます。",
 "No matches with &ldquo;Non-Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "「ノンベジのみ」が選択されているため、該当するメニューがありません。食事フィルターを解除すると、検索に一致する料理や飲み物が表示されます。",
 "Clear dietary filter": "食事フィルターを解除",
 "All prices in RM · Tap ADD on any dish to estimate your bill. Nothing is ordered or paid online.": "価格はすべてRM表示 · 各料理の「追加」をタップすると会計の目安を計算できます——オンラインでの注文・決済には対応しておりません。",
 "Veg only": "ベジのみ", "Non-Veg only": "ノンベジのみ",
 "Traditional Banana Leaf": "伝統のバナナリーフライス",
 "<h2>Eggs</h2>": "<h2>卵料理</h2>", ">Eggs <span": ">卵料理 <span",
 "Non-Vegetarian Ala Carte": "ノンベジタリアン単品料理", "Vegetarian Ala Carte": "ベジタリアン単品料理",
 "Non-Veg Ala Carte": "ノンベジタリアン単品料理",
 "Desserts": "デザート", "Beverages": "お飲み物",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber, tailored with your selection.": "ココナッツミルクでふっくらと炊き上げた香り豊かなご飯に、伝統的なサンバルソース、カリカリの小魚（イカンビリス）、香ばしいピーナッツ、きゅうりを添えたマレーシアの国民的料理。お好みのメインをお選びいただけます。",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber.": "ココナッツミルクでふっくらと炊き上げた香り豊かなご飯に、伝統的なサンバルソース、カリカリの小魚（イカンビリス）、香ばしいピーナッツ、きゅうりを添えたマレーシアの国民的料理。",
 "Exactly what you think they are. Just cooked exceptionally well.": "誰もが知っているおなじみの卵。だからこそ、焼き加減と職人の技に徹底的にこだわり、格別の美味しさに仕上げました。",
 "Traditional vegetarian sides and slow-simmered dhal.": "伝統的な製法で弱火でじっくりと煮込んだ「ダル（レンズ豆カレー）」と、滋味深い野菜のサイドディッシュ。",
 "Premium meat and seafood side portions to share.": "テーブルの皆様でシェアして楽しむのに最適な、厳選されたプレミアムなお肉＆新鮮なシーフードの単品メニュー。",
 "Sweet traditional finishes.": "お食事の最後を優雅に締めくくる、伝統的な甘い別腹スイーツ。",
 "Fragrant coconut rice with house sambal, crisp anchovies, roasted peanuts, cucumber, and your egg your way, golden boiled or sunny side up. The timeless original.": "自慢のココナッツライスに特製サンバルソース、カリカリの小魚、ローストピーナッツ、きゅうり、そしてお好みで選べる卵（ゆで卵 または 目玉焼き）を添えた、時代を超えて愛される伝統の味。",
 "Slow-cooked with fresh mint, coriander and green chilies, made rich with cashew and creamy yogurt.": "新鮮なミント、コリアンダー、青唐辛子をベースにじっくり煮込み、カシューナッツと濃厚なヨーグルトで奥深いコクを引き出したチキンカレー。",
 "Tangy, slow-simmered signature chili paste.": "爽やかな酸味と旨味が効いた特製サンバルチリペーストを使用し、弱火でとろりとなるまで煮込んだ癖になる味わいのチキン料理。",
 "Dry-fried in rich, deeply spiced local aromatics.": "現地の厳選されたスパイスとハーブをふんだんに使用し、水分を飛ばして旨味を凝縮させたマレーシア・スタイルのスパイシーな鶏肉のドライ炒め。",
 "Slow-braised mutton in a rich, deeply aromatic house masala.": "当店で独自にブレンドした芳醇なマサラソースを使用し、マトンを口の中でとろけるほど柔らかく煮込んだ濃厚な羊肉料理。",
 "Dry-roasted mutton with black pepper, fennel and fresh curry leaves.": "ピリッとした黒胡椒、爽やかなフェンネル、新鮮なカレーリーフを効かせ、マトンと一緒に香ばしくドライローストして風味を極限まで高めた一品。",
 "Plump prawns folded through our slow-simmered signature chili paste.": "弱火でじっくり煮込んで旨味を凝縮させた特製サンバルチリペーストに、プリプリの大きなエビを優しく絡めた極上のシーフード料理。",
 "Soft steamed white rice, the traditional base, mixed by hand with each curry in turn so every flavour comes through clean.": "ふっくら炊いた白ご飯こそが主役。手で一品ずつカレーと混ぜ合わせれば、それぞれの味わいがくっきりと引き立ちます。",
 "Punchy scrambled eggs with onion, green chili and fresh coriander.": "たっぷりの刻み玉ねぎ、青唐辛子、新鮮なコリアンダー（パクチー）を卵と一緒に香ばしく炒めた、パンチの効いたインド風スクランブルエッグ。",
 "Fluffy omelette laced with green chili, onion and warm spices.": "青唐辛子とみじん切りの玉ねぎ、そしてじんわり温まるスパイスの香りを織り交ぜて、ふっくらと焼き上げた特製オムレツ。",
 "Simple, golden and done exactly right.": "無駄なものを一切省き、シンプルながらも美しい黄金色に、最高の火加減で焼き上げた完璧なオムレツ。",
 "Comforting toor dhal simmered down with ripe tomatoes and garlic.": "完熟トマトと豊かな風味のニンニクをレンズ豆（ツールダル）と一緒にじっくり煮込んだ、ホッとする優しい味わいの豆カレー。",
 "Slow-cooked dhal folded through fresh spinach.": "とろとろになるまでじっくり炊き上げた豆のベースに、新鮮なほうれん草をたっぷりと加えてなめらかに仕上げたカレー。",
 "Gentle cow's milk gravy with turmeric and shallots: mild, warming and soothing.": "まろやかな牛乳ベースに、ターメリック（ウコン）とエシャロット（小型玉ねぎ）の香りを効かせた、優しくお腹を温めてくれる心安らぐソース。",
 "Fiery-sour pepper and tamarind broth; the great South Indian restorative.": "ピリッとした黒胡椒の辛みとタマリンドの酸味が絶妙に効いたスープ。南インドで古くから元気をチャージするために愛されてきた伝統の滋養スープです。",
 "Soft cottage cheese cubes in a spiced, silky masala.": "柔らかな自家製コテージチーズ（パニール）のキューブを、シルクのようになめらかでスパイシーな特製マサラソースで煮込んだ一品。",
 "Crisp golden tofu glazed in smoky house sambal.": "表面をカリッと香ばしく、中はふんわりと仕上げた厚揚げ豆腐に、スモーキーな特製サンバルソースをしっかりと絡めて旨味を引き立てた料理。",
 "Crackling spiced fritters, dangerously snackable.": "スパイスを効かせた衣を纏わせ、サクサクのクランチ食感に揚げた伝統野菜。一度食べたら手が止まらなくなる、やみつき度MAXのイノベーティブな野菜スナック。",
 "Premium boneless preparation": "厳選されたプレミアムな骨なし鶏肉に特製スパイスを揉み込み、ジューシーかつクリスピーに揚げた極上の鶏唐揚げ。",
 "Traditional pudding of gently simmering milk, infused with green cardamom, saffron threads and golden-roasted cashews.": "弱火でじっくり温めた濃厚でコクのあるミルクに、高貴な香りのグリーンカルダモン、気品溢れるサフラン、そして黄金色に香ばしくローストしたカシューナッツを加えて丁寧に仕上げた南インドの伝統的な高級プディング。",
 "Slow-simmered milk pudding with cardamom, saffron and roasted cashews.": "グリーンカルダモン、サフラン、ローストカシューナッツを加えてじっくり温めた伝統のミルクプディング。",
 "Melt-in-your-mouth semolina confection enriched with pure saffron ghee, plump sultanas, and toasted cashews.": "純粋なサフラン・ギー（精製バター）の高貴な香りと濃厚なコクをセモリナ粉にたっぷりと含ませ、大粒のジューシーなレーズンと香ばしいカシューナッツをアクセントに添えた、口に入れた瞬間に心地よくとろける贅沢な伝統和菓子風スイーツ。",
 "Aromatic semolina confection with saffron ghee, sultanas and toasted cashews.": "サフランギーの香るセモリナ粉に、レーズンとカシューナッツを添えた伝統スイーツ。",
 "Styled for photography. Actual dish presentation may vary from the image shown.": "写真は撮影用に盛り付けたものです。実際の盛り付けは写真と異なる場合がございます。",
 "MENU</button>": "メニュー</button>",
 "0 items · RM 0.00": "0 品 · RM 0.00",
 "View estimate ▴": "会計を見る ▴",
 ">Subtotal<": ">小計<",
 "Service charge (10%)": "サービス料 (10%)",
 "Service tax / SST (6%)": "サービス税 / SST (6%)",
 "Takeaway (RM 2 per bill)": "持ち帰り（1会計につき RM 2）",
 "Estimated total": "合計（目安）",
 "This is an estimate only, to help you plan your order. No payment is taken online. Final charges follow your printed bill; applicable taxes and charges may vary.": "この金額はご注文の目安です——オンラインでの事前決済は行えません。実際の金額はレシートに従い、税・手数料は変わる場合があります。",
 ">Clear all<": ">すべてクリア<",
 "<h2>Nasi Lemak</h2>": "<h2>ナシレマク</h2>",
 "Chai": "チャイ",
 "Masala Chai": "マサラチャイ",
 "Ginger Chai": "ジンジャーチャイ（生姜チャイ）",
 "Cardamom Chai": "カルダモンチャイ",
 "Black Chai": "ブラックチャイ（ミルクなし・ストレート）",
 "Honey Lemon Black Chai": "ハニーレモン・ブラックチャイ",
 "Sulaiman Black Chai": "スライマニ・ブラックチャイ",
 "Lemon Chai": "レモンチャイ",
 "Black Coffee": "ブラックコーヒー",
 "Bru Coffee": "ブル・コーヒー（インド最高級プレミアムコーヒー）",
 "Nescafe": "ネスカフェ",
 "Salt / Sweet Lassi": "プレーンラッシー（塩味 / 甘味 選択可能）",
 "Mango Lassi": "マンゴーラッシー",
 "Fresh Milk": "新鮮な生乳（プレーンミルク）",
 "\"name\": \"Nasi Lemak\"": "\"name\": \"ナシレマク\"",
 "\"name\": \"Eggs\"": "\"name\": \"卵料理\"",
 "Classic Nasi Lemak": "クラシック・ナシレマク",
 "Green Chicken Masala": "グリーンチキンマサラ",
 "Chicken Sambal": "チキンサンバル",
 "Chicken Varuval": "チキンヴァルヴァル",
 "Mutton Masala": "マトンマサラ",
 "Mutton Chukka": "マトンチュッカ",
 "Prawn Sambal": "エビのサンバル炒め",
 "Egg Bhurji": "エッグブルジ",
 "Masala Omelette": "マサラオムレツ",
 "Plain Omelette": "プレーンオムレツ",
 "Tomato Pappu (Tomato Dhal)": "トマトパップ（トマトダル）",
 "Palak Pappu (Spinach Dhal)": "パラックパップ（ほうれん草ダル）",
 "data-item=\"Tomato Pappu\"": "data-item=\"トマトパップ\"",
 "data-item=\"Palak Pappu\"": "data-item=\"パラックパップ\"",
 "Sothy": "ソティ",
 "Rasam": "ラッサム",
 "Paneer Masala": "パニールマサラ",
 "Tofu Sambal": "厚揚げ豆腐のサンバル炒め",
 "Deep Fried Snake Gourd": "ヘビウリのフリッター（スネークゴードのスパイス天ぷら）",
 "Chicken 65": "チキン65（骨なし）",
 "Apricot Delight": "アプリコット・ディライト",
 "Our signature masterpiece. Velvety layers of lush, slow-simmered apricot compote, delicate sponge cake, and chilled, cloud-like cream.": "当店が誇る至高のシグネチャー・マスターピース。弱火でじっくりコトコト煮込み、甘みと風味を最大限に凝縮させた贅沢なアプリコット（あんず）コンポート、繊細でしっとりとしたスポンジケーキ、そしてひんやり冷たい雲のように軽い極上クリームが織りなす、美しい層仕立ての高級デザート。",
 "Velvety layers of slow-simmered apricot compote, sponge cake and chilled cream.": "弱火でじっくり煮込んだアプリコットコンポート、しっとりスポンジケーキ、雲のように軽い極上クリームの層仕立てデザート。",
 "Payasam": "パヤサム",
 "Kesari": "ケサリ",
 "Ala Carte Rice": "ライス単品",
 "Herbal Ponni White Rice": "ハーブポンニ白ごはん",
 "Basmati Ghee Rice": "バスマティ・ギーライス",
 "Rice on its own, to pair with any curry from the menu.": "ライス単品。メニューのどのカレーにも合わせられます。",
 "Ponni rice steamed with gentle herbs. Light and fragrant, made to soak up curry.": "やさしいハーブとともに蒸し上げたポンニ米。軽やかで香り高く、カレーによく合います。",
 "Long-grain basmati tossed in ghee with whole spices and golden fried onion.": "長粒バスマティ米をギーで炒め、ホールスパイスと黄金色の揚げ玉ねぎを合わせました。",
 "Available soon": "近日提供",
 "Mango Soda": "マンゴーソーダ",
 "Plain Butter Cake": "プレーンバターケーキ",
 "Soft, buttery and gently golden at the edges. Simple, comforting, and very good alongside a hot chai.": "しっとりとやわらかなバター生地に、ふちはほんのり黄金色。素朴でやさしい味わいで、熱いチャイとよく合います。",
 "Soft buttery cake with a fine crumb and a lightly golden crust.": "きめ細やかな生地とほんのり黄金色の焼き色が特徴のバターケーキ。",
 "\"name\": \"Chai\"": "\"name\": \"チャイ\"",
 "\"name\": \"Masala Chai\"": "\"name\": \"マサラチャイ\"",
 "\"name\": \"Mango Lassi\"": "\"name\": \"マンゴーラッシー\"",
 "data-item=\"Chai (Hot)\"": "data-item=\"チャイ（ホット）\"",
 "Water": "お水",
 "data-item=\"Water (Hot)\"": "data-item=\"お水（ホット）\"",
 "data-item=\"Water (Iced)\"": "data-item=\"お水（アイス）\"",
 "data-item=\"Chai (Iced)\"": "data-item=\"チャイ（アイス）\"",
 "data-item=\"Masala Chai (Iced)\"": "data-item=\"マサラチャイ（アイス）\"",
 "data-item=\"Ginger Chai (Iced)\"": "data-item=\"ジンジャーチャイ（アイス）\"",
 "data-item=\"Cardamom Chai (Iced)\"": "data-item=\"カルダモンチャイ（アイス）\"",
 "data-item=\"Black Chai (Iced)\"": "data-item=\"ブラックチャイ（アイス）\"",
 "data-item=\"Sulaiman Black Chai (Iced)\"": "data-item=\"スライマニ・ブラックチャイ（アイス）\"",
 "data-item=\"Lemon Chai (Hot)\"": "data-item=\"レモンチャイ（ホット）\"",
 "All milk based beverages are made from Fresh Milk.": "ミルクを使用したドリンクは、すべて新鮮な生乳で作っています。",
 "data-item=\"Masala Chai (Hot)\"": "data-item=\"マサラチャイ（ホット）\"",
 "data-item=\"Ginger Chai (Hot)\"": "data-item=\"ジンジャーチャイ（ホット）\"",
 "data-item=\"Cardamom Chai (Hot)\"": "data-item=\"カルダモンチャイ（ホット）\"",
 "data-item=\"Black Chai (Hot)\"": "data-item=\"ブラックチャイ（ホット）\"",
 "data-item=\"Honey Lemon Black Chai (Hot)\"": "data-item=\"ハニーレモン・ブラックチャイ（ホット）\"",
 "data-item=\"Honey Lemon Black Chai (Iced)\"": "data-item=\"ハニーレモン・ブラックチャイ（アイス）\"",
 "data-item=\"Sulaiman Black Chai (Hot)\"": "data-item=\"スライマニ・ブラックチャイ（ホット）\"",
 "data-item=\"Lemon Chai (Iced)\"": "data-item=\"レモンチャイ（アイス）\"",
 "data-item=\"Bru Coffee (Hot)\"": "data-item=\"ブル・コーヒー（ホット）\"",
 "data-item=\"Bru Coffee (Iced)\"": "data-item=\"ブル・コーヒー（アイス）\"",
 "data-item=\"Black Coffee (Hot)\"": "data-item=\"ブラックコーヒー（ホット）\"",
 "data-item=\"Black Coffee (Iced)\"": "data-item=\"ブラックコーヒー（アイス）\"",
 "data-item=\"Nescafe (Hot)\"": "data-item=\"ネスカフェ（ホット）\"",
 "data-item=\"Nescafe (Iced)\"": "data-item=\"ネスカフェ（アイス）\"",
 "data-item=\"Lassi (Salt/Sweet)\"": "data-item=\"プレーンラッシー（塩味 / 甘味）\"",
 "data-item=\"Mango Lassi\"": "data-item=\"マンゴーラッシー\"",
 "data-item=\"Fresh Milk (Hot)\"": "data-item=\"新鮮な生乳（ホット）\"",
 "data-item=\"Fresh Milk (Iced)\"": "data-item=\"新鮮な生乳（アイス）\"",
 "Your thoughts help us serve you better:": "お客様の声が、より良いおもてなしにつながります。",
 "aria-label=\"Ishtaa — Home\"": "aria-label=\"Ishtaa — ホーム\"",
 # ---- October menu refresh ----
 "Chai &amp; Tea": "チャイ＆ティー",
 "Coffee &amp; Milk": "コーヒー＆ミルク",
 "Lassi, Juice &amp; Water": "ラッシー・ジュース・お水",
 "<span>Hot</span>": "<span>ホット</span>",
 "<span>Iced</span>": "<span>アイス</span>",
 "<span class=\"variant-fixed\">Iced</span>": "<span class=\"variant-fixed\">アイス</span>",
 "<span>Orange</span>": "<span>オレンジ</span>",
 "<span>Carrot</span>": "<span>キャロット</span>",
 "<legend class=\"sr-only\">Temperature</legend>": "<legend class=\"sr-only\">温度</legend>",
 "<legend class=\"sr-only\">Flavour</legend>": "<legend class=\"sr-only\">フレーバー</legend>",
 "\"name\": \"Hot\"": "\"name\": \"ホット\"",
 "\"name\": \"Iced\"": "\"name\": \"アイス\"",
 "\"name\": \"Orange\"": "\"name\": \"オレンジ\"",
 "\"name\": \"Carrot\"": "\"name\": \"キャロット\"",
 "Fresh Juice": "フレッシュジュース",
 "Fresh Juices": "フレッシュジュース",
 "Berries Lassi": "ベリーラッシー",
 "Triple 3 Mocktail": "Triple 3 モクテル",
 "data-item=\"Fresh Juices Orange\"": "data-item=\"フレッシュオレンジジュース\"",
 "data-item=\"Fresh Juices Carrot\"": "data-item=\"フレッシュキャロットジュース\"",
 "Evening Specials": "イブニングスペシャル",
 "Tea Time Snacks": "ティータイムスナック",
 "Idiyappam": "イディアッパム",
 "Medu Vada": "メドゥ・ワダ",
 "Potato Curry Puff": "ポテトカレーパフ",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries.": "手で押し出した米粉の細麺を蒸したてで。当店自慢のカレー3種を添えて。",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries. Served from 6 pm.": "手で押し出した米粉の細麺を蒸したてで。当店自慢のカレー3種を添えて。午後6時から提供。",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping.": "外はカリッと、中はふんわりの豆のドーナツ。ディップ用にカレー3種を添えて。",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping. Served from 6 pm.": "外はカリッと、中はふんわりの豆のドーナツ。ディップ用にカレー3種を添えて。午後6時から提供。",
 "Flaky golden pastry folded around a gently spiced potato filling.": "黄金色のサクサク生地で、やさしくスパイスを効かせたポテトを包みました。",
 "Flaky golden pastry folded around a gently spiced potato filling. Served 3 to 6 pm.": "黄金色のサクサク生地で、やさしくスパイスを効かせたポテトを包みました。午後3時〜6時に提供。",
 "South Indian tiffin favourites, made fresh for the evening.": "南インドの定番ティフィンを、夕方から作りたてで。",
 "Small bites for the afternoon, best with a hot chai.": "午後のひと口に。温かいチャイと一緒にどうぞ。",
 "<span class=\"when-off\">From 4 pm</span>": "<span class=\"when-off\">午後4時から</span>",
 "<span class=\"when-off\">From 6 pm</span>": "<span class=\"when-off\">午後6時から</span>",
 "<span class=\"when-off\">3 to 6 pm</span>": "<span class=\"when-off\">午後3時〜6時</span>",
 "<span class=\"when-on\" hidden>Serving now</span>": "<span class=\"when-on\" hidden>提供中</span>",
 "Takeaway: RM 2.00 per bill.": "テイクアウト：1会計につき RM 2.00。",
 "No service charge or SST on any of our prices.": "当店の価格にはサービス料・SSTはかかりません。",
},
"ko": {
 # ---- Round G: menu restructure ----
 "Banana Leaf with Herbal Ponni White Rice": "바나나잎 허브 폰니 백미밥 세트",
 "Banana Leaf with Basmati Ghee Rice": "바나나잎 바스마티 기 라이스 세트",
 "Banana Leaf — Herbal Ponni White Rice": "바나나잎 — 흰쌀밥",
 "Banana Leaf — Basmati Ghee Rice": "바나나잎 — 기 라이스",
 "The same beloved set, elevated with our signature ghee bagara rice tempered in pure ghee and whole spices.": "같은 구성 그대로, 퓨어 기와 통향신료로 향을 낸 시그니처 기 라이스로 업그레이드했습니다.",
 "Our classic South Indian meal served on banana leaf with three daily vegetables, tomato pappu, spinach pappu, sothy, rasam, papadam and tangy mango pickle.": "세 가지 데일리 채소, 토마토 파푸, 팔락 파푸, 소티, 라삼, 파파담, 새콤한 망고 피클을 곁들여 바나나잎에 차려내는 남인도 클래식 정식.",
 "Fried Chicken": "프라이드 치킨",
 "Chicken Curry": "치킨 커리",
 "Golden, juicy chicken fried in our house-spiced marinade.": "하우스 향신료에 재워 노릇하고 촉촉하게 튀겼습니다.",
 "Homestyle curry simmered with warm spices and fresh curry leaves.": "따뜻한 향신료와 커리잎으로 뭉근히 끓인 홈스타일 커리.",
 "Mutton Dhalca": "머튼 달차",
 "Tender mutton simmered with lentils, vegetables and gentle spices.": "부드러운 머튼을 렌틸콩·채소와 순한 향신료로 끓였습니다.",
 "Tawa Fried Prawns": "새우 타와 프라이",
 "Plump prawns seared hot on the tawa with bold spices.": "통통한 새우를 타와에서 강한 향신료와 함께 구워냈습니다.",
 "Prawn Sothy": "새우 소디",
 "Prawns folded through our gentle turmeric-milk sothy gravy.": "새우를 순한 강황 밀크 소디 그레이비에 버무렸습니다.",
 "Tawa Fried Sotong": "오징어 타와 프라이",
 "Tender squid flash-seared on the tawa with bold spices.": "부드러운 오징어를 타와에서 향신료와 재빨리 구워냈습니다.",
 "Sotong Sambal": "오징어 삼발",
 "Tender squid tossed in smoky house sambal.": "부드러운 오징어를 스모키한 하우스 삼발에 버무렸습니다.",
 "Fried Fish": "생선 튀김",
 "Fish Sambal": "생선 삼발",
 "Fish Curry": "생선 커리",
 "Boneless sea bass, marinated and fried till golden.": "뼈 없는 농어를 재워 노릇하게 튀겼습니다.",
 "Tenggiri Vanjaram in our slow-simmered signature chili paste.": "탱기리 반자람을 오래 끓인 시그니처 칠리 페이스트에 버무렸습니다.",
 "Tenggiri Vanjaram simmered in a tangy South Indian fish curry.": "탱기리 반자람을 새콤한 남인도식 생선 커리로 끓였습니다.",
 "Nasi Lemak with Fried Chicken": "나시르막 프라이드 치킨",
 "Nasi Lemak with Chicken Sambal": "나시르막 삼발 치킨",
 "Nasi Lemak with Chicken Rendang": "나시르막 치킨 른당",
 "Nasi Lemak with Mutton Varuval": "나시르막 머튼 와루왈",
 "Nasi Lemak with Mutton Masala": "나시르막 머튼 마살라",
 "Nasi Lemak with Fried Prawns": "나시르막 새우 튀김",
 "Nasi Lemak with Prawn Sambal": "나시르막 새우 삼발",
 "Fragrant coconut rice set with golden house-fried chicken.": "향긋한 코코넛 라이스에 하우스 프라이드 치킨을 곁들였습니다.",
 "Fragrant coconut rice with chicken in our slow-simmered signature sambal.": "향긋한 코코넛 라이스에 시그니처 삼발 치킨을 곁들였습니다.",
 "Fragrant coconut rice with rich, slow-cooked chicken rendang.": "향긋한 코코넛 라이스에 진한 치킨 른당을 곁들였습니다.",
 "Fragrant coconut rice with dry-roasted pepper-and-fennel mutton varuval.": "향긋한 코코넛 라이스에 후추·펜넬 머튼 와루왈을 곁들였습니다.",
 "Fragrant coconut rice with slow-braised aromatic mutton masala.": "향긋한 코코넛 라이스에 향긋한 머튼 마살라를 곁들였습니다.",
 "Fragrant coconut rice with crisp golden fried prawns.": "향긋한 코코넛 라이스에 바삭한 새우 튀김을 곁들였습니다.",
 "Fragrant coconut rice with plump prawns in signature sambal.": "향긋한 코코넛 라이스에 시그니처 삼발 새우를 곁들였습니다.",
 "Rose Milk": "로즈 밀크",
 "Milo": "마일로",
 "data-item=\"Rose Milk (Hot)\"": "data-item=\"로즈 밀크 (핫)\"",
 "data-item=\"Rose Milk (Iced)\"": "data-item=\"로즈 밀크 (아이스)\"",
 "data-item=\"Milo (Hot)\"": "data-item=\"마일로 (핫)\"",
 "data-item=\"Milo (Iced)\"": "data-item=\"마일로 (아이스)\"",
 "Every drink in one place, hot or iced.": "모든 음료를 한곳에 — 핫 또는 아이스.",
 "<span>= Chef Recommended</span>": "<span>= 셰프 추천</span>",
 "Chef Recommended": "셰프 추천",
 "from RM 12.90": "RM 12.90부터",
 "nasi lemak, traditional banana leaf with ghee rice, ala carte curries and more. Open Tue–Sun, 11am–10pm.": "나시르막, 바나나잎 기 라이스 정식, 단품 커리 등. 화–일 11am–10pm 영업.",
 "Nasi lemak, traditional banana leaf, house curries and chai.": "나시르막, 전통 바나나잎 정식, 하우스 커리와 짜이.",
 "— nasi lemak, traditional banana leaf with steamed or ghee rice, ala carte curries and chai.": "— 나시르막, 흰쌀밥 또는 기 라이스 바나나잎 정식, 단품 커리와 짜이.",
 "nasi lemak with fried chicken, rendang and more, traditional banana leaf with steamed white rice or signature ghee rice, ala carte vegetarian and non-vegetarian dishes, chai and lassi.": "프라이드 치킨·른당 나시르막, 흰쌀밥 또는 시그니처 기 라이스 바나나잎 정식, 채식·비채식 단품 요리, 짜이와 라씨.",
 "Premium boneless chicken, crisp outside and juicy inside.": "뼈 없는 프리미엄 치킨을 겉은 바삭, 속은 촉촉하게.",
 "Sodas": "소다",
 "(WhatsApp Only)": "(WhatsApp 전용)",
 "Polichattu Fish": "폴리차투 피시",
 "Whole seabass, wrapped and roasted in banana leaf": "농어 한 마리를 통째로 바나나잎에 싸서 구워냅니다",
 "Pink Guava Soda": "핑크 구아바 소다",
 "Blackcurrant Soda": "블랙커런트 소다",
 "Mixed Berries Soda": "믹스베리 소다",
 "Orange Soda": "오렌지 소다",
 "data-item=\"Pink Guava Soda\"": "data-item=\"핑크 구아바 소다\"",
 "data-item=\"Blackcurrant Soda\"": "data-item=\"블랙커런트 소다\"",
 "data-item=\"Mixed Berries Soda\"": "data-item=\"믹스베리 소다\"",
 "data-item=\"Orange Soda\"": "data-item=\"오렌지 소다\"",
 "Skip to content": "본문으로 건너뛰기",
 ">About<": ">소개<", ">Location<": ">위치<", ">Contact<": ">문의<",
 "View Menu": "메뉴 보기", ">Home</a>": ">홈</a>",
 ">Explore</h3>": ">둘러보기</h3>", ">Hours</h3>": ">영업시간</h3>", ">Menu</a>": ">메뉴</a>", ">Find us</a>": ">오시는 길</a>",
 "Mon: Closed": "월: 휴무", "Tue–Sun: 11 AM – 10 PM": "화–일 11 AM – 10 PM",
 "Monday: <span class=\"closed\">Closed</span>": "월요일: <span class=\"closed\">휴무</span>",
 "Tuesday – Sunday: 11:00 AM – 10:00 PM": "화요일–일요일: 11:00 AM – 10:00 PM",
 "© 2026 Ishtaa Sdn. Bhd. All rights reserved.": "© 2026 Ishtaa Sdn. Bhd. All rights reserved.",
 "Ishtaa — South Indian Fusion. Redefined.": "Ishtaa — 남인도 퓨전, 새로운 정의",
 "Now open · Bandar Mahkota Cheras": "정식 오픈 · Bandar Mahkota Cheras",
 "<span class=\"seg\">South Indian Fusion</span><br><span class=\"seg gold\">Redefined.</span>": "<span class=\"seg\">남인도 퓨전</span><br><span class=\"seg gold\">새롭게 정의하다.</span>",
 "Where the kitchens of South India meet the flavours of Malaysia": "남인도의 주방과 말레이시아의 맛이 만나는 곳",
 "Ishtaa's story": "Ishtaa 이야기",
 "South Indian cooking like you have never tasted before": "지금까지 경험하지 못한 남인도 요리",
 "<strong>Ishtaa</strong> brings you the rich, comforting tastes of South Indian food, made for the modern world, and made in Malaysia.": "<strong>Ishtaa</strong>는 남인도의 진하고 따뜻한 맛을 현대적인 감각으로, 말레이시아에서 선보입니다.",
 "Traditional banana leaf and time-tested family recipes from South India's great food regions, blended with the flavours we grew up around here: sambal, rendang, nasi lemak. In our kitchen, fresh hand-ground spices and slow-cooking secrets bring out deep, smoky, vibrant flavours that burst in every bite.": "남인도 각지에서 대대로 이어온 가정식 레시피와 전통 바나나 잎 요리에, 삼발·른당·나시르막 등 이곳에서 자란 우리에게 익숙한 맛을 더했습니다. 갓 갈아낸 향신료와 오랜 시간 정성껏 끓여내는 비법이 한 입마다 깊고 진한 풍미를 선사합니다.",
 "This is not South Indian food <em>or</em> Malaysian food. It's both, on one plate. That's the fusion.": "남인도 요리<em>냐</em> 말레이시아 요리냐가 아닙니다. 한 접시에 둘 다 담았습니다 — 그것이 바로 퓨전입니다.",
 "Ishtaa favourites": "인기 메뉴", "We recommend": "추천 메뉴",
 "See the full menu →": "전체 메뉴 보기 →",
 "In the heart of Bandar Mahkota Cheras": "Bandar Mahkota Cheras 중심에",
 ">Address</h3>": ">주소</h3>", ">Opening hours</h3>": ">영업시간</h3>", ">Get directions</h3>": ">오시는 길</h3>",
 "Contact &amp; reservations": "문의 및 예약",
 "Open in Waze": "Waze로 열기", "Open in Google Maps": "구글 지도로 열기", "Open in Apple Maps": "애플 지도로 열기",
 "Walk-ins are always welcome.": "예약 없이 방문하셔도 언제나 환영입니다.",
 "Map showing the location of Ishtaa restaurant in Bandar Mahkota Cheras": "Ishtaa 레스토랑 위치 지도 (Bandar Mahkota Cheras)",
 ">Questions<": ">질문<", "Frequently asked": "자주 묻는 질문",
 "What kind of food does Ishtaa serve?": "Ishtaa는 어떤 음식을 선보이나요?",
 "South Indian fusion: South Indian tradition meets Malaysian flavours. Nasi lemak with fried chicken and rendang, traditional banana leaf with steamed or ghee rice, ala carte dishes, chai and lassi.": "남인도 퓨전 — 남인도 전통과 말레이시아 풍미의 만남. 프라이드 치킨과 른당을 곁들인 나시르막, 흰쌀밥 또는 기 라이스를 고르는 전통 바나나 잎 정식, 다양한 단품 요리, 짜이와 라씨까지.",
 "When is Ishtaa open?": "영업시간이 어떻게 되나요?",
 "We're open Tuesday to Sunday, 11 AM to 10 PM, and closed on Mondays.": "화요일부터 일요일까지 오전 11시에서 오후 10시까지 영업하며, 월요일은 휴무입니다.",
 "Can I book a table?": "테이블 예약이 가능한가요?", "Can I book a table at Ishtaa?": "Ishtaa에서 테이블 예약이 가능한가요?",
 "Yes. Call us on <a href=\"tel:+60326020408\">+60 3-2602 0408</a> to reserve a table. Walk-ins are always welcome.": "네. <a href=\"tel:+60326020408\">+60 3-2602 0408</a> 으로 전화 주시면 예약해 드립니다. 예약 없이 방문하셔도 언제나 환영입니다.",
 "Do you offer takeaway or delivery?": "포장이나 배달이 되나요?", "Does Ishtaa offer takeaway or delivery?": "Ishtaa는 포장이나 배달이 되나요?",
 "Takeaway is available. Delivery through the major apps is planned, and this page will be updated the moment it's live.": "포장이 가능합니다. 주요 배달 앱 입점도 준비 중이며, 시작되는 대로 이 페이지에 업데이트하겠습니다.",
 "Menu — Ishtaa | South Indian Fusion Kitchen, Bandar Mahkota Cheras": "메뉴 — Ishtaa | 남인도 퓨전 키친, Bandar Mahkota Cheras",
 "The full Ishtaa menu: nasi lemak with varuval and rendang, signature ghee rice, traditional banana leaf, vegetarian and non-vegetarian ala carte, desserts, chai and lassi. Prices in RM. Bandar Mahkota Cheras, Selangor.": "Ishtaa 전체 메뉴: 바루발·른당 나시르막, 시그니처 기 라이스, 전통 바나나 잎 정식, 채식·육류 단품, 디저트, 짜이와 라씨. 가격은 RM 기준. Bandar Mahkota Cheras, Selangor.",
 "Ishtaa Menu — South Indian × Malaysian": "Ishtaa 메뉴 — 남인도 × 말레이시아",
 "Nasi lemak, banana leaf, signature ghee rice, chai. South Indian fusion in Cheras.": "나시르막, 바나나 잎, 기 라이스, 짜이. Cheras의 남인도 퓨전.",
 ">Menu</h1>": ">메뉴</h1>",
 "South Indian tradition, Malaysian soul.": "남인도의 전통, 말레이시아의 영혼.",
 "Search dishes or drinks": "메뉴 검색",
 "aria-label=\"Search the menu\"": "aria-label=\"메뉴 검색\"",
 "aria-label=\"Clear search\"": "aria-label=\"검색 지우기\"",
 "Nothing on the menu matches that. Try another word, like &ldquo;chicken&rdquo; or &ldquo;rice&rdquo;.": "일치하는 메뉴가 없습니다 — chicken, rice 같은 다른 단어로 검색해보세요.",
 # New recovery copy: owner/native-language review pending.
 "No matches with &ldquo;Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "'채식만'이 선택되어 일치하는 메뉴가 없습니다. 식단 필터를 해제하면 검색어에 맞는 음식이나 음료를 볼 수 있습니다.",
 "No matches with &ldquo;Non-Veg only&rdquo; selected. Clear the dietary filter to see matching dishes or drinks.": "'육류·해산물만'이 선택되어 일치하는 메뉴가 없습니다. 식단 필터를 해제하면 검색어에 맞는 음식이나 음료를 볼 수 있습니다.",
 "Clear dietary filter": "식단 필터 해제",
 "All prices in RM · Tap ADD on any dish to estimate your bill. Nothing is ordered or paid online.": "모든 가격은 RM 기준 · 메뉴의 '담기'를 눌러 예상 금액을 계산해보세요 — 온라인 주문·결제는 없습니다.",
 "Veg only": "채식만", "Non-Veg only": "육류·해산물만",
 "Traditional Banana Leaf": "전통 바나나 리프 라이스",
 "<h2>Eggs</h2>": "<h2>달걀 요리</h2>", ">Eggs <span": ">달걀 요리 <span",
 "Non-Vegetarian Ala Carte": "미트 & 시푸드 단품 요리", "Vegetarian Ala Carte": "비건 & 베지테리언 단품",
 "Non-Veg Ala Carte": "미트 & 시푸드 단품 요리",
 "Desserts": "디저트", "Beverages": "음료",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber, tailored with your selection.": "은은한 코코넛 풍미의 밥에 전통 삼발 소스, 바삭한 멸치, 고소한 땅콩, 아삭한 오이를 곁들여 취향에 따라 즐기는 말레이시아 대표 요리",
 "Fragrant coconut rice served with traditional sambal, crisp anchovies, peanuts, and cucumber.": "은은한 코코넛 풍미의 밥에 전통 삼발 소스, 바삭한 멸치, 고소한 땅콩, 아삭한 오이를 곁들인 말레이시아 대표 요리",
 "Exactly what you think they are. Just cooked exceptionally well.": "모두가 잘 아는 바로 그 맛, 하지만 차원이 다른 완성도로 구워낸 특별한 달걀 요리입니다.",
 "Traditional vegetarian sides and slow-simmered dhal.": "전통 방식 그대로 은근한 불에 푹 끓여낸 달(Dhal, 렌틸콩 커리)과 다채로운 야채 사이드 메뉴입니다.",
 "Premium meat and seafood side portions to share.": "함께 나누어 먹기 좋은 프리미엄 육류 및 신선한 해산물 단품 메뉴입니다.",
 "Sweet traditional finishes.": "식사를 달콤하게 마무리해 줄 전통 디저트 메뉴입니다.",
 "Fragrant coconut rice with house sambal, crisp anchovies, roasted peanuts, cucumber, and your egg your way, golden boiled or sunny side up. The timeless original.": "은은한 코코넛 밥에 특제 삼발 소스, 바삭한 멸치, 볶은 땅콩, 오이, 그리고 취향에 따라 선택하는 계란(삶은 달걀 또는 반숙 후라이)을 곁들인 변함없는 전통의 맛",
 "Slow-cooked with fresh mint, coriander and green chilies, made rich with cashew and creamy yogurt.": "신선한 민트, 고수, 풋고추를 넣고 푹 끓여낸 뒤, 고소한 캐슈넛과 부드러운 요거트로 깊은 풍미를 더한 치킨 요리",
 "Tangy, slow-simmered signature chili paste.": "새콤달콤한 특제 삼발 고추 페이스트를 넣어 은근한 불에 졸여낸 중독성 있는 맛의 닭고기 요리",
 "Dry-fried in rich, deeply spiced local aromatics.": "현지의 다채로운 향신료와 아로마를 넣고 물기 없이 바싹 볶아내어 깊은 향을 살린 말레이시아식 닭볶음 요리",
 "Slow-braised mutton in a rich, deeply aromatic house masala.": "매장에서 직접 배합한 깊고 진한 향의 특제 마살라 소스에 부드럽게 푹 졸여낸 양고기 찜 요리",
 "Dry-roasted mutton with black pepper, fennel and fresh curry leaves.": "알싸한 흑후추, 향긋한 펜넬, 신선한 커리 잎을 넣고 양고기와 함께 바싹 볶아내어 풍미를 극대화한 요리",
 "Plump prawns folded through our slow-simmered signature chili paste.": "은근한 불에 푹 졸여내어 깊은 맛을 낸 특제 삼발 고추 페이스트에 통통한 새우를 부드럽게 버무려낸 요리",
 "Soft steamed white rice, the traditional base, mixed by hand with each curry in turn so every flavour comes through clean.": "포슬포슬한 흰쌀밥이 바로 이 상의 중심입니다. 손으로 카레를 하나씩 비벼 먹으면 각각의 풍미가 또렷하게 살아납니다.",
 "Punchy scrambled eggs with onion, green chili and fresh coriander.": "양파, 풋고추, 신선한 고수를 넣고 볶아내어 알싸하면서도 풍미가 톡톡 터지는 인도식 스크램블 에그",
 "Fluffy omelette laced with green chili, onion and warm spices.": "풋고추, 양파, 그리고 따뜻한 풍미의 향신료를 넣어 폭신하게 부쳐낸 인도풍 오믈렛",
 "Simple, golden and done exactly right.": "기본에 충실하여 노릇노릇하고 완벽하게 구워낸 담백한 오믈렛",
 "Comforting toor dhal simmered down with ripe tomatoes and garlic.": "잘 익은 토마토와 알싸한 마늘을 넣고 푹 끓여내어 마음까지 편안해지는 투르 달(렌틸콩 커리) 요리",
 "Slow-cooked dhal folded through fresh spinach.": "은근한 불에 오랫동안 끓여낸 달에 신선한 시금치를 듬뿍 넣어 부드럽게 어우러진 요리",
 "Gentle cow's milk gravy with turmeric and shallots: mild, warming and soothing.": "고소한 우유 베이스에 강황과 샬롯(미니 양파)을 넣어 끓여낸 은은하고 따뜻하며 속을 편안하게 달래주는 소스",
 "Fiery-sour pepper and tamarind broth; the great South Indian restorative.": "매콤새콤한 통후추와 타마린드 육수로 끓여내어 입맛을 돋우고 기운을 북돋아 주는 남인도식 전통 보양 수프",
 "Soft cottage cheese cubes in a spiced, silky masala.": "부드러운 코티지 치즈 큐브를 매콤하면서도 실크처럼 부드러운 마살라 소스에 졸여낸 요리",
 "Crisp golden tofu glazed in smoky house sambal.": "겉은 바삭하고 속은 촉촉하게 구워낸 두부에 스모키한 특제 삼발 소스를 입혀 감칠맛을 살린 요리",
 "Crackling spiced fritters, dangerously snackable.": "향신료 반죽을 입혀 바삭하게 튀겨내어 한 번 맛보면 멈출 수 없는 중독성 강한 이색 야채 튀김",
 "Premium boneless preparation": "엄선한 프리미엄 순살 닭고기를 향신료에 마리네이드하여 바삭하게 튀겨낸 요리",
 "Traditional pudding of gently simmering milk, infused with green cardamom, saffron threads and golden-roasted cashews.": "은근한 불에 푹 끓여낸 고소한 우유에 은은한 향의 그린 카다멈, 향긋한 사프란, 그리고 노릇하게 볶아낸 고소한 캐슈넛을 넣어 만든 전통 푸딩",
 "Slow-simmered milk pudding with cardamom, saffron and roasted cashews.": "그린 카다멈, 사프란, 노릇하게 볶은 캐슈넛을 넣어 푹 끓여낸 전통 밀크 푸딩",
 "Melt-in-your-mouth semolina confection enriched with pure saffron ghee, plump sultanas, and toasted cashews.": "최상급 사프란 기(Ghee) 버터의 깊은 풍미에 달콤한 건포도와 바삭한 캐슈넛을 곁들여 입안에서 사르르 녹아내리는 부드러운 식감의 세몰리나 전통 과자",
 "Aromatic semolina confection with saffron ghee, sultanas and toasted cashews.": "사프란 기(Ghee) 버터의 깊은 풍미에 달콤한 건포도와 바삭한 캐슈넛을 곁들인 세몰리나 전통 과자",
 "Styled for photography. Actual dish presentation may vary from the image shown.": "사진은 촬영을 위해 연출된 것으로, 실제 제공되는 음식의 모양은 사진과 다를 수 있습니다.",
 "MENU</button>": "메뉴</button>",
 "0 items · RM 0.00": "0 개 · RM 0.00",
 "View estimate ▴": "예상 금액 보기 ▴",
 ">Subtotal<": ">소계<",
 "Service charge (10%)": "봉사료 (10%)",
 "Service tax / SST (6%)": "서비스세 / SST (6%)",
 "Takeaway (RM 2 per bill)": "포장 (계산서당 RM 2)",
 "Estimated total": "예상 합계",
 "This is an estimate only, to help you plan your order. No payment is taken online. Final charges follow your printed bill; applicable taxes and charges may vary.": "이 금액은 주문 계획을 위한 참고용입니다 — 온라인 결제는 없습니다. 실제 금액은 영수증 기준이며 세금과 수수료는 달라질 수 있습니다.",
 ">Clear all<": ">전체 삭제<",
 "<h2>Nasi Lemak</h2>": "<h2>나시레막 (Nasi Lemak)</h2>",
 "\"name\": \"Nasi Lemak\"": "\"name\": \"나시레막\"",
 "\"name\": \"Eggs\"": "\"name\": \"달걀 요리\"",
 "Classic Nasi Lemak": "클래식 나시레막",
 "Green Chicken Masala": "그린 치킨 마살라",
 "Chicken Sambal": "닭고기 삼발 볶음",
 "Chicken Varuval": "닭고기 바루발",
 "Mutton Masala": "양고기 마살라",
 "Mutton Chukka": "양고기 추카",
 "Prawn Sambal": "새우 삼발 볶음",
 "Egg Bhurji": "에그 부르지",
 "Masala Omelette": "마살라 오믈렛",
 "Plain Omelette": "플레인 오믈렛",
 "Tomato Pappu (Tomato Dhal)": "토마토 파푸 (토마토 달)",
 "Palak Pappu (Spinach Dhal)": "팔락 파푸 (시금치 달)",
 "data-item=\"Tomato Pappu\"": "data-item=\"토마토 파푸\"",
 "data-item=\"Palak Pappu\"": "data-item=\"팔락 파푸\"",
 "Sothy": "소티",
 "Rasam": "라삼",
 "Paneer Masala": "파니르 마살라",
 "Tofu Sambal": "두부 삼발 볶음",
 "Deep Fried Snake Gourd": "사각수리 튀김 (스네이크 고드 튀김)",
 "Chicken 65": "치킨 65 (순살)",
 "Apricot Delight": "살구 딜라이트 (에이프리콧 딜라이트)",
 "Our signature masterpiece. Velvety layers of lush, slow-simmered apricot compote, delicate sponge cake, and chilled, cloud-like cream.": "매장 최고의 시그니처 마스터피스. 은근한 불에 졸여내어 깊은 풍미를 더한 살구 컴포트와 부드러운 스폰지 케이크, 그리고 구름처럼 가볍고 시원한 크림이 부드러운 층을 이루는 고급 디저트",
 "Velvety layers of slow-simmered apricot compote, sponge cake and chilled cream.": "은근한 불에 졸여내어 깊은 풍미를 더한 살구 컴포트와 부드러운 스폰지 케이크, 시원한 크림이 층을 이루는 고급 디저트",
 "Payasam": "파야삼",
 "Kesari": "케사리",
 "Ala Carte Rice": "라이스 단품",
 "Herbal Ponni White Rice": "허브 폰니 백미밥",
 "Basmati Ghee Rice": "바스마티 기 라이스",
 "Rice on its own, to pair with any curry from the menu.": "라이스 단품. 메뉴의 어떤 커리와도 잘 어울립니다.",
 "Ponni rice steamed with gentle herbs. Light and fragrant, made to soak up curry.": "은은한 허브와 함께 쪄낸 폰니 쌀밥. 가볍고 향긋해 커리와 잘 어울립니다.",
 "Long-grain basmati tossed in ghee with whole spices and golden fried onion.": "길쭉한 바스마티 쌀을 기 버터에 볶아 통향신료와 노릇한 튀긴 양파를 더했습니다.",
 "Available soon": "곧 제공 예정",
 "Mango Soda": "망고 소다",
 "Plain Butter Cake": "플레인 버터 케이크",
 "Soft, buttery and gently golden at the edges. Simple, comforting, and very good alongside a hot chai.": "부드럽고 촉촉한 버터 케이크로, 가장자리는 은은한 황금빛을 띱니다. 소박하고 따뜻한 맛으로 뜨거운 짜이와 잘 어울립니다.",
 "Soft buttery cake with a fine crumb and a lightly golden crust.": "결이 고운 부드러운 버터 케이크, 은은한 황금빛 겉면.",
 "Chai": "차이 티",
 "Masala Chai": "마살라 차이",
 "Ginger Chai": "진저 차이 (생강 차이)",
 "Cardamom Chai": "카다멈 차이",
 "Black Chai": "블랙 차이 (스트레이트 티)",
 "Honey Lemon Black Chai": "허니 레몬 블랙 차이",
 "Sulaiman Black Chai": "술라이마니 블랙 차이",
 "Lemon Chai": "레몬 차이",
 "Bru Coffee": "브루 커피 (인도 프리미엄 커피)",
 "Black Coffee": "블랙 커피",
 "Nescafe": "네스카페",
 "Salt / Sweet Lassi": "플레인 라씨 (솔트 / 스위트 선택)",
 "Mango Lassi": "망고 라씨",
 "Fresh Milk": "신선한 생우유",
 "\"name\": \"Chai\"": "\"name\": \"차이 티\"",
 "\"name\": \"Masala Chai\"": "\"name\": \"마살라 차이\"",
 "\"name\": \"Mango Lassi\"": "\"name\": \"망고 라씨\"",
 "data-item=\"Chai (Hot)\"": "data-item=\"차이 티 (핫)\"",
 "Water": "물",
 "data-item=\"Water (Hot)\"": "data-item=\"물 (핫)\"",
 "data-item=\"Water (Iced)\"": "data-item=\"물 (아이스)\"",
 "data-item=\"Chai (Iced)\"": "data-item=\"차이 티 (아이스)\"",
 "data-item=\"Masala Chai (Iced)\"": "data-item=\"마살라 차이 (아이스)\"",
 "data-item=\"Ginger Chai (Iced)\"": "data-item=\"진저 차이 (아이스)\"",
 "data-item=\"Cardamom Chai (Iced)\"": "data-item=\"카다멈 차이 (아이스)\"",
 "data-item=\"Black Chai (Iced)\"": "data-item=\"블랙 차이 (아이스)\"",
 "data-item=\"Sulaiman Black Chai (Iced)\"": "data-item=\"술라이마니 블랙 차이 (아이스)\"",
 "data-item=\"Lemon Chai (Hot)\"": "data-item=\"레몬 차이 (핫)\"",
 "All milk based beverages are made from Fresh Milk.": "우유가 들어간 모든 음료는 신선한 생우유로 만듭니다.",
 "data-item=\"Masala Chai (Hot)\"": "data-item=\"마살라 차이 (핫)\"",
 "data-item=\"Ginger Chai (Hot)\"": "data-item=\"진저 차이 (핫)\"",
 "data-item=\"Cardamom Chai (Hot)\"": "data-item=\"카다멈 차이 (핫)\"",
 "data-item=\"Black Chai (Hot)\"": "data-item=\"블랙 차이 (핫)\"",
 "data-item=\"Honey Lemon Black Chai (Hot)\"": "data-item=\"허니 레몬 블랙 차이 (핫)\"",
 "data-item=\"Honey Lemon Black Chai (Iced)\"": "data-item=\"허니 레몬 블랙 차이 (아이스)\"",
 "data-item=\"Sulaiman Black Chai (Hot)\"": "data-item=\"술라이마니 블랙 차이 (핫)\"",
 "data-item=\"Lemon Chai (Iced)\"": "data-item=\"레몬 차이 (아이스)\"",
 "data-item=\"Bru Coffee (Hot)\"": "data-item=\"브루 커피 (핫)\"",
 "data-item=\"Bru Coffee (Iced)\"": "data-item=\"브루 커피 (아이스)\"",
 "data-item=\"Black Coffee (Hot)\"": "data-item=\"블랙 커피 (핫)\"",
 "data-item=\"Black Coffee (Iced)\"": "data-item=\"블랙 커피 (아이스)\"",
 "data-item=\"Nescafe (Hot)\"": "data-item=\"네스카페 (핫)\"",
 "data-item=\"Nescafe (Iced)\"": "data-item=\"네스카페 (아이스)\"",
 "data-item=\"Lassi (Salt/Sweet)\"": "data-item=\"플레인 라씨 (솔트/스위트)\"",
 "data-item=\"Mango Lassi\"": "data-item=\"망고 라씨\"",
 "data-item=\"Fresh Milk (Hot)\"": "data-item=\"신선한 생우유 (핫)\"",
 "data-item=\"Fresh Milk (Iced)\"": "data-item=\"신선한 생우유 (아이스)\"",
 "Your thoughts help us serve you better:": "고객님의 소중한 의견이 더 나은 서비스를 만듭니다.",
 "aria-label=\"Ishtaa — Home\"": "aria-label=\"Ishtaa — 홈\"",
 # ---- October menu refresh ----
 "Chai &amp; Tea": "차이 & 티",
 "Coffee &amp; Milk": "커피 & 밀크",
 "Lassi, Juice &amp; Water": "라씨, 주스 & 물",
 "<span>Hot</span>": "<span>핫</span>",
 "<span>Iced</span>": "<span>아이스</span>",
 "<span class=\"variant-fixed\">Iced</span>": "<span class=\"variant-fixed\">아이스</span>",
 "<span>Orange</span>": "<span>오렌지</span>",
 "<span>Carrot</span>": "<span>당근</span>",
 "<legend class=\"sr-only\">Temperature</legend>": "<legend class=\"sr-only\">온도</legend>",
 "<legend class=\"sr-only\">Flavour</legend>": "<legend class=\"sr-only\">맛</legend>",
 "\"name\": \"Hot\"": "\"name\": \"핫\"",
 "\"name\": \"Iced\"": "\"name\": \"아이스\"",
 "\"name\": \"Orange\"": "\"name\": \"오렌지\"",
 "\"name\": \"Carrot\"": "\"name\": \"당근\"",
 "Fresh Juice": "생과일 주스",
 "Fresh Juices": "생과일 주스",
 "Berries Lassi": "베리 라씨",
 "Triple 3 Mocktail": "Triple 3 목테일",
 "data-item=\"Fresh Juices Orange\"": "data-item=\"생오렌지 주스\"",
 "data-item=\"Fresh Juices Carrot\"": "data-item=\"생당근 주스\"",
 "Evening Specials": "저녁 스페셜",
 "Tea Time Snacks": "티타임 스낵",
 "Idiyappam": "이디야빰",
 "Medu Vada": "메두 바다",
 "Potato Curry Puff": "감자 커리퍼프",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries.": "손으로 눌러 뽑은 부드러운 쌀국수를 갓 쪄서 하우스 커리 세 가지와 함께 냅니다.",
 "Soft, hand-pressed string hoppers, steamed fresh and served with three of our house curries. Served from 6 pm.": "손으로 눌러 뽑은 부드러운 쌀국수를 갓 쪄서 하우스 커리 세 가지와 함께 냅니다. 오후 6시부터 제공.",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping.": "겉은 바삭하고 속은 폭신한 렌틸콩 도넛, 찍어 먹는 하우스 커리 세 가지와 함께.",
 "Crisp lentil doughnuts, light and fluffy inside, with three house curries for dipping. Served from 6 pm.": "겉은 바삭하고 속은 폭신한 렌틸콩 도넛, 찍어 먹는 하우스 커리 세 가지와 함께. 오후 6시부터 제공.",
 "Flaky golden pastry folded around a gently spiced potato filling.": "노릇하고 바삭한 페이스트리에 은은한 향신료의 감자 소를 채웠습니다.",
 "Flaky golden pastry folded around a gently spiced potato filling. Served 3 to 6 pm.": "노릇하고 바삭한 페이스트리에 은은한 향신료의 감자 소를 채웠습니다. 오후 3시~6시 제공.",
 "South Indian tiffin favourites, made fresh for the evening.": "저녁을 위해 갓 만든 남인도 티핀 인기 메뉴.",
 "Small bites for the afternoon, best with a hot chai.": "오후의 간단한 한입, 따뜻한 차이와 함께 즐기세요.",
 "<span class=\"when-off\">From 4 pm</span>": "<span class=\"when-off\">오후 4시부터</span>",
 "<span class=\"when-off\">From 6 pm</span>": "<span class=\"when-off\">오후 6시부터</span>",
 "<span class=\"when-off\">3 to 6 pm</span>": "<span class=\"when-off\">오후 3시~6시</span>",
 "<span class=\"when-on\" hidden>Serving now</span>": "<span class=\"when-on\" hidden>지금 제공 중</span>",
 "Takeaway: RM 2.00 per bill.": "포장: 계산서당 RM 2.00.",
 "No service charge or SST on any of our prices.": "모든 가격에 서비스 요금 및 SST가 없습니다.",
},
}


# TEMPORARY (Oct 2026): English-only dish renames. zh/ja/ko keep the old names,
# so each new English name reuses the old name's translation. To revert, put
# the old names back in menu.html, index.html and FAV_SOURCES, then delete this.
EN_RENAMED = {
    "Kerala Fried Chicken": "Fried Chicken",
    "Chicken Vepudu": "Chicken Varuval",
    "Hariyali Chicken": "Green Chicken Masala",
    "Hyderabadi Mutton Dalcha": "Mutton Dhalca",
    "Royyala Iguru (Prawns)": "Prawn Sambal",
    "Tawa Fried Royyalu (Prawns)": "Tawa Fried Prawns",
    "Royyala Sothy (Prawns)": "Prawn Sothy",
    "Tawa Fried Fish": "Fried Fish",
    "Andhra Fish Pulusu": "Fish Curry",
    "Fried Potlakaya": "Deep Fried Snake Gourd",
    "Basmathi Ghee Bagara Annam": "Basmati Ghee Rice",
    "Arati Bhojanam with Herbal Ponni White Rice": "Banana Leaf with Herbal Ponni White Rice",
    "Arati Bhojanam with Basmathi Ghee Bagara Annam": "Banana Leaf with Basmati Ghee Rice",
    "Arati Bhojanam — Herbal Ponni White Rice": "Banana Leaf — Herbal Ponni White Rice",
    "Arati Bhojanam — Basmathi Ghee Bagara Annam": "Banana Leaf — Basmati Ghee Rice",
}
for _t in T.values():
    for _new, _old in EN_RENAMED.items():
        _t[_new] = _t[_old]


def localize(src_html, page, prefix, cfg, table):
    h = src_html
    code = cfg["code"]
    # -- structural, before text translation --
    h = h.replace('<html lang="en">', f'<html lang="{code}">')
    h = h.replace('content="en_MY"', f'content="{cfg["og"]}"')
    h = h.replace('"inLanguage": "en"', f'"inLanguage": "{code}"')
    # localized canonical + og:url + schema url/hasMenu (logo/@id/hasMap untouched)
    if page == "index.html":
        h = h.replace('rel="canonical" href="https://www.ishtaa.my/"', f'rel="canonical" href="https://www.ishtaa.my/{prefix}/"')
        h = h.replace('property="og:url" content="https://www.ishtaa.my/"', f'property="og:url" content="https://www.ishtaa.my/{prefix}/"')
        h = h.replace('"url": "https://www.ishtaa.my/"', f'"url": "https://www.ishtaa.my/{prefix}/"')
        h = h.replace('"hasMenu": "https://www.ishtaa.my/menu"', f'"hasMenu": "https://www.ishtaa.my/{prefix}/menu"')
    else:
        # Targeted: only canonical + og:url get localised. hreflang/x-default and
        # the shared schema @id must keep pointing at the English /menu URLs.
        h = h.replace('rel="canonical" href="https://www.ishtaa.my/menu"', f'rel="canonical" href="https://www.ishtaa.my/{prefix}/menu"')
        h = h.replace('property="og:url" content="https://www.ishtaa.my/menu"', f'property="og:url" content="https://www.ishtaa.my/{prefix}/menu"')
    # CJK font for this locale
    h = h.replace('&family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&display=swap',
                  f'&family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family={cfg["font"]}:wght@400;500;600;700&display=swap')
    # asset paths -> root-relative so they resolve from /zh/ /ja/ /ko/ too.
    # Regex roots every local src (scripts, images) — robust to ?v= stamps and
    # new files, unlike the old exact-filename list. Page-nav hrefs stay relative
    # (handled just below); only the stylesheet + icon hrefs need rooting.
    h = re.sub(r'(?<![\w-])src="(?!https?://|//|/|data:)', 'src="/', h)
    h = h.replace('href="styles.min.css', 'href="/styles.min.css')
    h = h.replace('rel="icon" href="brand-mark.svg"', 'rel="icon" href="/brand-mark.svg"')
    # brand + footer home links -> locale home (protect the switcher's EN link first)
    h = h.replace('href="/" hreflang="en"', 'href="__EN_HOME__" hreflang="en"')
    h = h.replace('href="/"', f'href="/{prefix}/"')
    h = h.replace('href="__EN_HOME__" hreflang="en"', 'href="/" hreflang="en"')
    # switcher: current language label + aria-current
    h = h.replace('<span class="lang-cur">EN</span>', f'<span class="lang-cur">{cfg["label"]}</span>')
    h = h.replace(' hreflang="en" aria-current="true"', ' hreflang="en"')
    h = h.replace(f' hreflang="{code}" lang="{code}"', f' hreflang="{code}" lang="{code}" aria-current="true"')
    # Inject English search aliases onto menu dishes/drinks so a localized page
    # can still be searched with English keywords (the visible text is translated
    # below, but data-en stays English — lowercase, so it never matches a dict key).
    if page == "menu.html":
        def _dish_en(m):
            text = re.sub(r"<[^>]+>", " ", m.group(1))
            text = re.sub(r"\s+", " ", text).strip().lower().replace('"', "")
            for new in sorted(EN_RENAMED, key=len, reverse=True):  # TEMPORARY: old names
                text = text.replace(new.lower(), EN_RENAMED[new].lower())
            return m.group(0).replace('<article class="dish', f'<article data-en="{text}" class="dish', 1)
        h = re.sub(r'<article class="dish[^"]*">(.*?)</article>', _dish_en, h, flags=re.S)
        h = re.sub(r'<tr><td>([^<]+)',
                   lambda m: f'<tr data-en="{m.group(1).strip().lower()}"><td>{m.group(1)}', h)

    # -- text translation, longest strings first --
    # Each substitution is parked behind a placeholder so already-translated
    # text can never be re-matched by a shorter key. Without this, a value
    # containing its own key (e.g. "Sothy" -> "\u7d22\u63d0\uff08Sothy\uff09") got
    # translated twice, yielding nested duplicates.
    parked = []
    for en, local in sorted(table.items(), key=lambda kv: -len(kv[0])):
        if en not in h:
            continue
        token = "\x00%d\x00" % len(parked)
        parked.append(local)
        h = h.replace(en, token)
    for i, local in enumerate(parked):
        h = h.replace("\x00%d\x00" % i, local)
    return h


def minify_css():
    """Conservative minify: strip comments, indentation and blank lines only —
    never rewrites declarations, so it cannot break the CSS. Pages reference
    styles.min.css; styles.css stays the readable source of truth."""
    css = Path("styles.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    lines = [ln.strip() for ln in css.splitlines()]
    out = "\n".join(ln for ln in lines if ln)
    print(f"styles.min.css prepared ({len(css)} -> {len(out)} bytes)")
    return out


# Homepage "We recommend" cards quote menu prices. data-rec -> the menu card(s)
# it speaks for: a "from RM x" price must equal the cheapest listed dish, a plain
# "RM x" must equal that one dish exactly.
FAV_SOURCES = {
    "banana-leaf": ["Arati Bhojanam with Herbal Ponni White Rice", "Arati Bhojanam with Basmathi Ghee Bagara Annam"],
    "green-chicken-masala": ["Hariyali Chicken"],
    "mutton-masala": ["Mutton Masala"],
    "prawn-sambal": ["Royyala Iguru (Prawns)"],
    "butter-cake": ["Plain Butter Cake"],
    "chicken-65": ["Chicken 65"],
}


def check_prices():
    """Fail the build if a price disagrees with itself anywhere.

    A price is written in up to four places — the visible card, the bill
    estimator's data-price, the JSON-LD offer, and the homepage favourite that
    quotes it. They drifted once (the homepage sat at RM 12.50 for a fortnight
    after the banana leaf went to RM 12.90), so the build now checks them.
    """
    menu = Path("menu.html").read_text(encoding="utf-8")
    home = Path("index.html").read_text(encoding="utf-8")
    errors = []

    schema = {}  # name -> every offer price (a drink lists one offer per version)
    for line in menu.splitlines():
        m = re.search(r'"@type": "MenuItem", "name": "([^"]+)"(.*)', line)
        if m:
            schema[m.group(1)] = [float(p) for p in re.findall(r'"price": "([\d.]+)"', m.group(2))]

    dishes = {}
    for m in re.finditer(r'<article class="dish[^"]*">(.*?)</article>', menu, re.S):
        card = m.group(1)
        name = re.search(r"<h3>(.*?)</h3>", card).group(1)
        vis = re.search(r'<span class="price">RM ([\d.]+)</span>', card)
        est = re.search(r'class="stepper"[^>]*data-price="([\d.]+)"', card)
        variants = [float(p) for p in re.findall(r'<input type="radio"[^>]*data-price="([\d.]+)"', card)]
        chosen = re.search(r'<input type="radio"[^>]*data-price="([\d.]+)"[^>]* checked', card)
        if not vis:
            errors.append(f"{name}: missing visible price")
            continue
        dishes[name] = float(vis.group(1))
        if not re.fullmatch(r"\d+\.\d\d", vis.group(1)):
            errors.append(f"{name}: price RM {vis.group(1)} is not written to two decimals")
        if est and abs(dishes[name] - float(est.group(1))) > 0.001:
            errors.append(f"{name}: card shows RM {vis.group(1)} but estimator adds {est.group(1)}")
        if variants and (not chosen or abs(float(chosen.group(1)) - dishes[name]) > 0.001):
            errors.append(f"{name}: card shows RM {vis.group(1)} but the selected version costs otherwise")
        if name not in schema:
            errors.append(f"{name}: no JSON-LD MenuItem")
        elif sorted(schema[name]) != sorted(variants or [dishes[name]]):
            errors.append(f"{name}: card prices {sorted(variants or [dishes[name]])} but schema says {sorted(schema[name])}")

    seen_recs = set()
    for attrs, card in re.findall(r'<div\b([^>]*\bclass="fav-card[^\"]*"[^>]*)>(.*?)</div>', home, re.S):
        rec_match = re.search(r'\bdata-rec="([^"]+)"', attrs)
        if not rec_match:
            continue
        rec = rec_match.group(1)
        if rec in seen_recs:
            errors.append(f'homepage card "{rec}" is duplicated')
        seen_recs.add(rec)
        price_match = re.search(r'<span class="fav-price">([^<]+)</span>', card)
        if not price_match:
            errors.append(f'homepage card "{rec}" has no visible price')
            continue
        label = price_match.group(1)
        if rec not in FAV_SOURCES:
            errors.append(f'homepage card "{rec}" is not in FAV_SOURCES — add it')
            continue
        missing = [d for d in FAV_SOURCES[rec] if d not in dishes]
        if missing:
            errors.append(f"homepage card {rec} points at missing dish(es) {missing}")
            continue
        raw_match = re.search(r"([\d.]+)", label)
        if not raw_match:
            errors.append(f'homepage "{rec}" has no numeric price')
            continue
        raw = raw_match.group(1)
        if not re.fullmatch(r"\d+\.\d\d", raw):
            errors.append(f'homepage "{rec}" shows {label!r}, not written to two decimals')
        shown = float(raw)
        truth = min(dishes[d] for d in FAV_SOURCES[rec])
        if abs(shown - truth) > 0.001:
            errors.append(f'homepage "{rec}" shows {label!r} but the menu says RM {truth:.2f}')

    for rec in sorted(FAV_SOURCES.keys() - seen_recs):
        errors.append(f'homepage card "{rec}" is missing')

    if errors:
        raise SystemExit("price check failed:\n  " + "\n  ".join(errors))
    print(f"prices consistent: {len(dishes)} dishes, {len(schema)} schema offers, "
          f"{len(seen_recs)} homepage cards")



def source_date(path):
    """The date a page's content last actually changed.

    Uses the file's last commit date so a no-op rebuild does not bump it.
    Falls back to today when the file has uncommitted edits, or when git is
    unavailable (for example, a zip download without Git history).
    """
    try:
        # Compare with HEAD, not just the index: staged edits are changes too.
        dirty = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", path],
                               capture_output=True).returncode != 0
        if not dirty:
            out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path],
                                 capture_output=True, text=True, check=True).stdout.strip()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", out):
                return out
    except Exception:
        pass
    return date.today().isoformat()


def stamp_dates():
    """Keep sitemap lastmod and JSON-LD dateModified honest.

    These sat at 2026-07-23 for eight weeks across three menu changes, which
    tells crawlers nothing has moved. Now derived on every build.
    """
    outputs = {}
    home_d, menu_d = source_date("index.html"), source_date("menu.html")
    for f, d in (("index.html", home_d), ("menu.html", menu_d)):
        s = Path(f).read_text(encoding="utf-8")
        s2 = re.sub(r'("dateModified": ")\d{4}-\d{2}-\d{2}(")', r"\g<1>" + d + r"\g<2>", s)
        outputs[f] = s2
        if s2 != s:
            print(f"  {f}: dateModified -> {d}")
    sm = Path("sitemap.xml").read_text(encoding="utf-8")
    def one(m):
        loc = m.group(1)
        d = menu_d if loc.rstrip("/").endswith("menu") else home_d
        return f"<loc>{loc}</loc><lastmod>{d}</lastmod>"
    sm2 = re.sub(r"<loc>([^<]+)</loc><lastmod>\d{4}-\d{2}-\d{2}</lastmod>", one, sm)
    outputs["sitemap.xml"] = sm2
    if sm2 != sm:
        print(f"  sitemap.xml: lastmod -> home {home_d}, menu {menu_d}")
    return outputs


def _tr(lang, name):
    """Best-effort lookup of a dish or drink name in the translation table."""
    d = T.get(lang) or {}
    base = name.split(" (")[0].strip()
    for key in (name, base, f"<td>{name}</td>", f"<td>{base}</td>",
                f'"name": "{name}"', f'"name": "{base}"'):
        if key in d:
            return re.sub(r"<[^>]+>|^\"name\": \"|\"$", "", d[key]).strip()
    return ""


def menu_exports():
    """docs/ menu exports are derived data, like zh/ja/ko.

    They drifted two months out of date once. Regenerating them here means
    they cannot silently disagree with the menu again.
    """
    s = Path("menu.html").read_text(encoding="utf-8")
    rows, md = [], ["# Ishtaa Menu — Structured List", "",
                    "*Generated from menu.html by build-i18n.py. Prices in RM.*", ""]
    for sid, body in re.findall(r'<section class="menu-section" id="([^"]+)">([\s\S]*?)</section>', s):
        title = re.search(r"<h2>(.*?)</h2>", body).group(1)
        soon_section = 'class="soon-tag"' in body
        items = []
        for cls, card in re.findall(r'<article class="dish([^"]*)">((?:(?!</article>)[\s\S])*)</article>', body):
            name = html.unescape(re.search(r"<h3>(.*?)</h3>", card).group(1))
            price = re.search(r'<span class="price">RM ([\d.]+)</span>', card).group(1)
            veg = "Veg" if 'class="veg-ind' in card else "Non-Veg"
            rec = "rec-flower" in card
            soon = "dish--soon" in cls or soon_section
            when = re.search(r'<span class="when-off">(.*?)</span>', card)
            note = "Available soon" if soon else (when.group(1) if when else "")
            versions = re.findall(r'data-item="([^"]+)" data-price="([\d.]+)"[^>]*><span>([^<]+)</span>', card)
            if versions:  # drink with a Hot | Iced (or flavour) switch
                for item, pr, label in versions:
                    serve = label if label in ("Hot", "Iced") else "Iced"
                    items.append((html.unescape(item), serve, f"{float(pr):.2f}", veg, rec, note))
            else:
                serve = "Iced" if 'class="variant-fixed"' in card else ""
                items.append((name, serve, price, veg, rec, note))
        if not items:
            continue
        md.append(f"## {title}")
        md.append("")
        for name, serve, price, veg, rec, note in items:
            label = name if (not serve or name.endswith(")")) else f"{name} ({serve})"
            md.append(f"- **{label}**{' ⭐' if rec else ''} — RM {price} · {veg}"
                      + (f" · {note}" if note else ""))
            rows.append([title, label, _tr("zh", name), _tr("ja", name), _tr("ko", name),
                         serve, price, veg, "Yes" if rec else "", "", "", note])
        md.append("")
    hdr = ['Category', 'Item (EN)', 'Item (中文)', 'Item (日本語)', 'Item (한국어)', 'Serve',
           'Price (RM)', 'Type', 'Chef Rec', 'Food Cost (RM)', 'Units Sold', 'Notes']
    q = lambda v: '"' + str(v).replace('"', '""') + '"'
    csv = "\n".join(",".join(q(c) for c in r) for r in [hdr] + rows) + "\n"
    md += ["## Copy-paste for Google Sheets (4 languages)", "", "```csv", csv.rstrip(), "```", ""]
    print(f"  docs/ menu exports prepared: {len(rows)} rows")
    return {"docs/ishtaa-menu-4lang.csv": csv, "docs/ishtaa-menu-list.md": "\n".join(md)}


def validate_schema(page, content):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', content, re.S)
    if not blocks:
        raise ValueError(f"{page}: missing JSON-LD schema")
    for block in blocks:
        try:
            json.loads(block)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{page}: invalid JSON-LD: {exc}") from exc


def write_outputs(outputs):
    """Prepare all files before replacement; never truncate a live output.

    Validation has already completed. Replacements are atomic per file, not a
    multi-file transaction: publish only after the entire build exits cleanly.
    """
    pending = {name: text for name, text in outputs.items()
               if not Path(name).exists() or Path(name).read_text(encoding="utf-8") != text}
    # Same filesystem as the outputs, so os.replace is atomic for each file.
    with tempfile.TemporaryDirectory(prefix=".ishtaa-build-", dir=".") as staging:
        for name, text in pending.items():
            staged = Path(staging) / name
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(text, encoding="utf-8")
            if Path(name).exists():
                staged.chmod(Path(name).stat().st_mode & 0o777)
        for name in pending:
            Path(name).parent.mkdir(parents=True, exist_ok=True)
            os.replace(Path(staging) / name, name)


def main():
    check_prices()
    outputs = stamp_dates()
    for page in ("index.html", "menu.html"):
        validate_schema(page, outputs[page])
    outputs["styles.min.css"] = minify_css()
    for prefix, cfg in LANGS.items():
        for page in ("index.html", "menu.html"):
            src = outputs[page]
            out = localize(src, page, prefix, cfg, T[prefix])
            name = f"{prefix}/{page}"
            validate_schema(name, out)
            outputs[name] = out
            print(f"{name} prepared, schema valid")

    outputs.update(menu_exports())
    write_outputs(outputs)
    print("Validated build outputs written successfully")


if __name__ == "__main__":
    main()
