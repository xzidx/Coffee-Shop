from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database
from config import OWNER_ID, SHOP_NAME, CURRENCY_SYMBOL

def is_owner(user_id: int) -> bool:
    if not OWNER_ID or OWNER_ID == 0:
        return True
    return user_id == OWNER_ID

async def remove_old_customer_button(context: ContextTypes.DEFAULT_TYPE, user_id: int):
    """Removes the button from the customer's previous message so only the newest one has it!"""
    old_msg_id = context.application.bot_data.get(f"last_btn_{user_id}")
    if old_msg_id:
        try:
            await context.bot.edit_message_reply_markup(chat_id=user_id, message_id=old_msg_id, reply_markup=None)
        except Exception:
            pass

async def owner_order_action_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not is_owner(update.effective_user.id):
        await query.answer("🚫 Unauthorized", show_alert=True)
        return
    await query.answer()
    parts = query.data.split("_")
    action, order_id = parts[1], int(parts[2])
    order = database.get_order(order_id)
    if not order:
        return
    items_str = "\n".join([f"  • {i['quantity']}x {i['item_name']}" for i in database.get_order_items(order_id)])
    base = f"🚨 *ORDER #{order_id}*\n👤 Customer: {order['full_name']}\n🍽 Type: {order['order_type']} ({order['table_number']})\n📝 Notes: {order['notes']}\n💰 Total: {CURRENCY_SYMBOL}{order['total_amount']:.2f}\n\n"
    
    customer_menu_button = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Place Another Order / Main Menu", callback_data="start_home")]
    ])

    if action == "accept":
        database.update_order_status(order_id, "confirmed")
        new_status = base + "🕒 Status: *CONFIRMED & PREPARING ☕*"
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("☕ Mark Order Ready", callback_data=f"owner_ready_{order_id}")]])
        try:
            if query.message.photo or query.message.caption is not None:
                await query.edit_message_caption(caption=new_status, parse_mode="Markdown", reply_markup=keyboard)
            else:
                await query.edit_message_text(text=new_status, parse_mode="Markdown", reply_markup=keyboard)
        except Exception as e:
            print(f"Update message error: {e}")
            
        # Clean up old button and send new one!
        await remove_old_customer_button(context, order['user_id'])
        try:
            msg = await context.bot.send_message(
                chat_id=order['user_id'],
                text=f"✅ *Order Confirmed!*\n\nGood news! Your order *#{order_id}* has been accepted by our barista and is being prepared! ☕",
                parse_mode="Markdown",
                reply_markup=customer_menu_button
            )
            context.application.bot_data[f"last_btn_{order['user_id']}"] = msg.message_id
        except Exception as e:
            print(f"Could not notify customer: {e}")

    elif action == "ready":
        database.update_order_status(order_id, "ready")
        new_status = base + "🕒 Status: *READY FOR PICKUP 🎉*"
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🎉 Complete Order", callback_data=f"owner_complete_{order_id}")]])
        try:
            if query.message.photo or query.message.caption is not None:
                await query.edit_message_caption(caption=new_status, parse_mode="Markdown", reply_markup=keyboard)
            else:
                await query.edit_message_text(text=new_status, parse_mode="Markdown", reply_markup=keyboard)
        except Exception as e:
            print(f"Update message error: {e}")
            
        # Clean up old button and send new one!
        await remove_old_customer_button(context, order['user_id'])
        try:
            msg = await context.bot.send_message(
                chat_id=order['user_id'],
                text=f"☕🎉 *Order Ready!*\n\nYour order *#{order_id}* is freshly prepared and READY for collection/service! Enjoy!",
                parse_mode="Markdown",
                reply_markup=customer_menu_button
            )
            context.application.bot_data[f"last_btn_{order['user_id']}"] = msg.message_id
        except Exception as e:
            print(f"Could not notify customer: {e}")

    elif action == "complete":
        database.update_order_status(order_id, "completed")
        new_status = base + "🕒 Status: *COMPLETED ✅*"
        try:
            if query.message.photo or query.message.caption is not None:
                await query.edit_message_caption(caption=new_status, parse_mode="Markdown")
            else:
                await query.edit_message_text(text=new_status, parse_mode="Markdown")
        except Exception as e:
            print(f"Update message error: {e}")
            
        # Clean up old button and attach button ONLY to the bottom completed message!
        await remove_old_customer_button(context, order['user_id'])
        try:
            msg = await context.bot.send_message(
                chat_id=order['user_id'],
                text=f"🎉 *Thank You!*\n\nYour order *#{order_id}* is completed. Thank you for choosing *{SHOP_NAME}*! Have a wonderful day!",
                parse_mode="Markdown",
                reply_markup=customer_menu_button
            )
            context.application.bot_data[f"last_btn_{order['user_id']}"] = msg.message_id
        except Exception as e:
            print(f"Could not notify customer: {e}")

    elif action == "reject":
        database.update_order_status(order_id, "cancelled")
        new_status = base + "🕒 Status: *CANCELLED / REJECTED ❌*"
        try:
            if query.message.photo or query.message.caption is not None:
                await query.edit_message_caption(caption=new_status, parse_mode="Markdown")
            else:
                await query.edit_message_text(text=new_status, parse_mode="Markdown")
        except Exception as e:
            print(f"Update message error: {e}")
            
        await remove_old_customer_button(context, order['user_id'])
        try:
            msg = await context.bot.send_message(
                chat_id=order['user_id'],
                text=f"❌ *Order Notice*\n\nSorry, your order *#{order_id}* could not be verified or fulfilled at this time. Please speak with staff or start a new order below.",
                parse_mode="Markdown",
                reply_markup=customer_menu_button
            )
            context.application.bot_data[f"last_btn_{order['user_id']}"] = msg.message_id
        except Exception as e:
            print(f"Could not notify customer: {e}")

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("🚫 Unauthorized")
        return
    text = f"👑 *{SHOP_NAME} — Owner Dashboard*"
    keyboard = [
        [InlineKeyboardButton("📊 Today's Sales Summary", callback_data="admin_stats")],
        [InlineKeyboardButton("⏳ Active Orders", callback_data="admin_active_orders")],
        [InlineKeyboardButton("🍽 Toggle Menu Availability", callback_data="admin_menu_manage")]
    ]
    if update.message:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    summary = database.get_daily_summary()
    text = f"📊 *Today's Sales Summary*\n\n📦 Total Orders: *{summary['total_orders']}*\n💰 Revenue: *{CURRENCY_SYMBOL}{summary['total_revenue']:.2f}*"
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]))

async def admin_active_orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    active = database.get_orders_by_status("pending", 10) + database.get_orders_by_status("confirmed", 10)
    if not active:
        await query.edit_message_text("🏖 *No Active Orders*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]))
        return
    text = "⏳ *Active Orders*\n\n"
    kb = []
    for o in active:
        text += f"• *#{o['id']}* ({o['full_name']}) — {o['status'].upper()}\n"
        if o['status'] == 'pending': kb.append([InlineKeyboardButton(f"✅ Accept #{o['id']}", callback_data=f"owner_accept_{o['id']}")])
        elif o['status'] == 'confirmed': kb.append([InlineKeyboardButton(f"☕ Mark #{o['id']} Ready", callback_data=f"owner_ready_{o['id']}")])
    kb.append([InlineKeyboardButton("🔙 Back", callback_data="admin_panel")])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def admin_menu_manage_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    items = database.get_menu_items(available_only=False)
    kb = [[InlineKeyboardButton(f"{'✅' if i['is_available'] else '❌ Sold Out'} | {i['name']}", callback_data=f"toggle_avail_{i['id']}")] for i in items]
    kb.append([InlineKeyboardButton("🔙 Back", callback_data="admin_panel")])
    await query.edit_message_text("🍽 *Click to Toggle Item Availability:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def toggle_item_availability_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    database.toggle_item_availability(int(query.data.split("_")[2]))
    await admin_menu_manage_callback(update, context)