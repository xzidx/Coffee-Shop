import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database
from config import SHOP_NAME, CURRENCY_SYMBOL, OWNER_ID, PAYMENT_BANK_NAME, PAYMENT_ACCOUNT_NAME

def get_cart(context: ContextTypes.DEFAULT_TYPE) -> dict:
    if 'cart' not in context.user_data:
        context.user_data['cart'] = {}
    return context.user_data['cart']

def calculate_cart_total(cart: dict) -> float:
    return sum(item['price'] * item['quantity'] for item in cart.values())

def count_cart_items(cart: dict) -> int:
    return sum(item['quantity'] for item in cart.values())

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = f"👋 Welcome to *{SHOP_NAME}*, {user.first_name}!\n\nBrowse our menu and place your order directly here below:"
    keyboard = [
        [InlineKeyboardButton("📖 Browse Menu", callback_data="menu_categories")],
        [InlineKeyboardButton("🛒 View Cart", callback_data="view_cart")],
        [InlineKeyboardButton("ℹ️ Shop Info", callback_data="shop_info")]
    ]
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def menu_categories_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    categories = database.get_categories()
    cart = get_cart(context)
    text = f"📋 *{SHOP_NAME} Menu*\nSelect a category:"
    keyboard = [[InlineKeyboardButton(cat['name'], callback_data=f"cat_{cat['id']}")] for cat in categories]
    if count_cart_items(cart) > 0:
        keyboard.append([InlineKeyboardButton(f"🛒 View Cart ({count_cart_items(cart)} items - {CURRENCY_SYMBOL}{calculate_cart_total(cart):.2f})", callback_data="view_cart")])
    keyboard.append([InlineKeyboardButton("🏠 Home / Main Menu", callback_data="start_home")])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def category_items_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data.split("_")[1])
    items = database.get_menu_items(category_id=cat_id, available_only=True)
    text = "📂 Select an item to add to your cart:" if items else "No items available."
    keyboard = [[InlineKeyboardButton(f"{item['name']} — {CURRENCY_SYMBOL}{item['price']:.2f}", callback_data=f"item_{item['id']}")] for item in items]
    keyboard.append([InlineKeyboardButton("🔙 Back to Categories", callback_data="menu_categories")])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def item_detail_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    item = database.get_menu_item(int(query.data.split("_")[1]))
    if not item or not item['is_available']:
        await query.answer("Unavailable", show_alert=True)
        return
    text = f"☕ *{item['name']}*\n💰 Price: *{CURRENCY_SYMBOL}{item['price']:.2f}*\n📝 _{item['description']}_"
    keyboard = [
        [InlineKeyboardButton("➕ Add 1", callback_data=f"add_{item['id']}_1"), InlineKeyboardButton("➕ Add 2", callback_data=f"add_{item['id']}_2")],
        [InlineKeyboardButton("🔙 Back to Categories", callback_data="menu_categories"), InlineKeyboardButton("🛒 View Cart", callback_data="view_cart")]
    ]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def add_to_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    _, item_id_str, qty_str = query.data.split("_")
    item = database.get_menu_item(int(item_id_str))
    cart = get_cart(context)
    if item_id_str in cart:
        cart[item_id_str]['quantity'] += int(qty_str)
    else:
        cart[item_id_str] = {'id': item['id'], 'name': item['name'], 'price': item['price'], 'quantity': int(qty_str)}
    await query.answer(f"Added {qty_str}x {item['name']} to cart!")
    await item_detail_callback(update, context)

async def view_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cart = get_cart(context)
    if not cart:
        await query.edit_message_text("🛒 *Your Cart is Empty*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📖 Browse Menu", callback_data="menu_categories")]]))
        return
    text = "🛒 *Your Shopping Cart*\n\n"
    keyboard = []
    for str_id, item in cart.items():
        text += f"• *{item['quantity']}x* {item['name']} — {CURRENCY_SYMBOL}{item['price']*item['quantity']:.2f}\n"
        keyboard.append([InlineKeyboardButton(f"➖ Remove 1 {item['name']}", callback_data=f"rm_{str_id}")])
    text += f"\n💰 *Total: {CURRENCY_SYMBOL}{calculate_cart_total(cart):.2f}*"
    keyboard.append([InlineKeyboardButton("🧹 Clear Cart", callback_data="clear_cart"), InlineKeyboardButton("🚀 Proceed to Checkout", callback_data="checkout_start")])
    keyboard.append([InlineKeyboardButton("📖 Continue Shopping", callback_data="menu_categories")])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def remove_from_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    str_id = query.data.split("_")[1]
    cart = get_cart(context)
    if str_id in cart:
        cart[str_id]['quantity'] -= 1
        if cart[str_id]['quantity'] <= 0:
            del cart[str_id]
    await view_cart_callback(update, context)

async def clear_cart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['cart'] = {}
    await view_cart_callback(update, context)

async def checkout_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = "📝 *Step 1/3: How would you like to receive your order?*"
    keyboard = [
        [InlineKeyboardButton("🍽️ Dine-in (At Table)", callback_data="checkout_type_dinein")],
        [InlineKeyboardButton("🛍️ Takeaway / To-Go", callback_data="checkout_type_takeaway")],
        [InlineKeyboardButton("🔙 Back to Cart", callback_data="view_cart")]
    ]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def checkout_type_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    order_type = query.data.split("_")[2]
    context.user_data['order_type'] = 'Dine-in' if order_type == 'dinein' else 'Takeaway'
    if order_type == 'dinein':
        text = "📍 *Step 2/3: Select your Table Number:*"
        keyboard = [
            [InlineKeyboardButton(f"Table {i}", callback_data=f"checkout_table_Table {i}") for i in range(1, 6)],
            [InlineKeyboardButton(f"Table {i}", callback_data=f"checkout_table_Table {i}") for i in range(6, 11)],
            [InlineKeyboardButton("🏢 Counter / Not Seated", callback_data="checkout_table_Counter")]
        ]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        context.user_data['table_number'] = 'Takeaway'
        await ask_notes_step(query, context)

async def checkout_table_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['table_number'] = query.data.split("_")[2]
    await ask_notes_step(query, context)

async def ask_notes_step(query, context):
    text = "✏️ *Step 2b: Any special instructions?*"
    keyboard = [
        [InlineKeyboardButton("⏩ Standard (No Notes)", callback_data="checkout_notes_None")],
        [InlineKeyboardButton("🧊 Less Ice", callback_data="checkout_notes_Less Ice")],
        [InlineKeyboardButton("🍬 Less Sugar (50%)", callback_data="checkout_notes_Less Sugar (50%)")],
        [InlineKeyboardButton("🥛 Oat Milk", callback_data="checkout_notes_Oat Milk")]
    ]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def checkout_notes_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    notes = query.data.split("_")[2]
    context.user_data['notes'] = notes if notes != 'None' else 'Standard preparation'
    total = calculate_cart_total(get_cart(context))
    text = f"💳 *Step 3/3: Payment Method*\nTotal Due: *{CURRENCY_SYMBOL}{total:.2f}*"
    keyboard = [
        [InlineKeyboardButton("📱 QR Code Payment (Universal KHQR)", callback_data="checkout_pay_qr")],
        [InlineKeyboardButton("💵 Cash at Counter", callback_data="checkout_pay_cash")]
    ]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def checkout_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pay_type = query.data.split("_")[2]
    context.user_data['payment_method'] = 'KHQR Scan' if pay_type == 'qr' else 'Cash'
    cart = get_cart(context)
    total = calculate_cart_total(cart)
    
    if pay_type == 'qr':
        context.user_data['waiting_for_receipt'] = True
        caption_text = (
            f"📱 *Universal KHQR Payment Required*\n\n"
            f"Please scan with *ABA, ACLEDA, Wing, or Bakong* and transfer exactly *{CURRENCY_SYMBOL}{total:.2f}*:\n\n"
            f"🏦 Bank: *{PAYMENT_BANK_NAME}*\n"
            f"👤 Account Name: *{PAYMENT_ACCOUNT_NAME}*\n\n"
            f"📸 *IMPORTANT: Please upload/send a photo screenshot of your payment receipt right here in this chat to complete your order!*"
        )
        keyboard = [[InlineKeyboardButton("❌ Cancel Order", callback_data="menu_categories")]]
        
        qr_file = "khqr.jpg" if os.path.exists("khqr.jpg") else ("khqr.png" if os.path.exists("khqr.png") else None)
        if qr_file:
            await context.bot.send_photo(
                chat_id=query.message.chat_id,
                photo=open(qr_file, "rb"),
                caption=caption_text,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            await query.message.delete()
        else:
            await query.edit_message_text(caption_text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        summary_text = (
            f"📋 *Final Order Review*\n\n"
            f"🍽 Type: *{context.user_data['order_type']}* ({context.user_data['table_number']})\n"
            f"📝 Notes: _{context.user_data['notes']}_\n"
            f"💳 Payment: *Cash upon collection*\n\n"
            f"💰 *Total Due: {CURRENCY_SYMBOL}{total:.2f}*"
        )
        keyboard = [
            [InlineKeyboardButton("✅ Confirm & Place Order Now", callback_data="confirm_final_order")],
            [InlineKeyboardButton("❌ Cancel", callback_data="menu_categories")]
        ]
        await query.edit_message_text(summary_text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def receipt_photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('waiting_for_receipt'):
        return
    user = update.effective_user
    cart = get_cart(context)
    if not cart:
        await update.message.reply_text("❌ Your cart is empty. Please start a new order from /menu.")
        return
    photo = update.message.photo[-1]
    total = calculate_cart_total(cart)
    cart_items = list(cart.values())
    order_id = database.create_order(user.id, f"@{user.username}" if user.username else str(user.id), user.first_name or "Customer", context.user_data['order_type'], context.user_data['table_number'], context.user_data['notes'], total, "KHQR Screenshot Verified", cart_items)
    context.user_data['waiting_for_receipt'] = False
    context.user_data['cart'] = {}
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Place Another Order / Main Menu", callback_data="start_home")]
    ])
    msg = await update.message.reply_text(
        f"🎉 *Payment Receipt Received & Order Placed!*\n\n"
        f"🎫 *Order #{order_id}*\n"
        f"🕒 Status: *Pending Barista Verification*\n"
        f"We forwarded your screenshot to the barista. We will notify you here as soon as it's verified!",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    # Save this message ID so admin updates can remove the button later!
    context.application.bot_data[f"last_btn_{user.id}"] = msg.message_id
    
    if OWNER_ID and OWNER_ID != 0:
        items_str = "\n".join([f"  • {item['quantity']}x {item['name']}" for item in cart_items])
        caption = f"🚨 *NEW KHQR PAID ORDER #{order_id}* 🚨\n\n👤 Customer: {user.first_name} (@{user.username or user.id})\n🍽 Type: {context.user_data['order_type']} ({context.user_data['table_number']})\n📝 Notes: {context.user_data['notes']}\n💳 Payment Proof: *Receipt Screenshot Attached Below ⬇️*\n\n☕ *Items:*\n{items_str}\n\n💰 *Total Paid: {CURRENCY_SYMBOL}{total:.2f}*"
        owner_kb = [[InlineKeyboardButton("✅ Verify & Accept", callback_data=f"owner_accept_{order_id}"), InlineKeyboardButton("❌ Reject Payment", callback_data=f"owner_reject_{order_id}")]]
        try:
            await context.bot.send_photo(chat_id=OWNER_ID, photo=photo.file_id, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(owner_kb))
        except Exception as e:
            print(f"Could not alert owner: {e}")

async def confirm_final_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    cart = get_cart(context)
    if not cart:
        await query.edit_message_text("❌ Cart empty.")
        return
    total = calculate_cart_total(cart)
    cart_items = list(cart.values())
    order_id = database.create_order(user.id, f"@{user.username}" if user.username else str(user.id), user.first_name or "Customer", context.user_data['order_type'], context.user_data['table_number'], context.user_data['notes'], total, context.user_data['payment_method'], cart_items)
    context.user_data['cart'] = {}
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Place Another Order / Main Menu", callback_data="start_home")]
    ])
    msg = await query.edit_message_text(
        f"🎉 *Order Placed Successfully!*\n\n"
        f"🎫 *Order #{order_id}*\n"
        f"🕒 Status: *Pending Barista Confirmation*\n"
        f"We will notify you here as soon as preparation starts!",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    # Save this message ID so admin updates can remove the button later!
    context.application.bot_data[f"last_btn_{user.id}"] = msg.message_id
    
    if OWNER_ID and OWNER_ID != 0:
        items_str = "\n".join([f"  • {item['quantity']}x {item['name']}" for item in cart_items])
        owner_text = f"🚨 *NEW ORDER #{order_id}*\n👤 Customer: {user.first_name} (@{user.username or user.id})\n🍽 Type: {context.user_data['order_type']} ({context.user_data['table_number']})\n📝 Notes: {context.user_data['notes']}\n💳 Payment: {context.user_data['payment_method']}\n\n☕ *Items:*\n{items_str}\n\n💰 *Total: {CURRENCY_SYMBOL}{total:.2f}*"
        owner_kb = [[InlineKeyboardButton("✅ Accept Order", callback_data=f"owner_accept_{order_id}"), InlineKeyboardButton("❌ Reject", callback_data=f"owner_reject_{order_id}")]]
        try:
            await context.bot.send_message(chat_id=OWNER_ID, text=owner_text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(owner_kb))
        except Exception as e:
            print(f"Could not alert owner: {e}")

async def shop_info_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(f"🏪 *About {SHOP_NAME}*\nWe serve freshly brewed coffee and snacks!\n⏰ Open 7:00 AM – 8:00 PM Daily", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Back to Main Menu", callback_data="start_home")]]))