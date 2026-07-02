import logging
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters
import config, seed
from handlers import customer, admin

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

def main():
    print("=====================================================")
    print("   ☕ COFFEE SHOP TELEGRAM BOT STARTING UP...        ")
    print("=====================================================")
    
    seed.seed_database()
    application = ApplicationBuilder().token(config.BOT_TOKEN).build()

    # Commands
    application.add_handler(CommandHandler("start", customer.start_command))
    application.add_handler(CommandHandler("menu", customer.start_command))
    application.add_handler(CommandHandler("admin", admin.admin_command))

    # Customer Callbacks
    application.add_handler(CallbackQueryHandler(customer.start_command, pattern="^start_home$"))
    application.add_handler(CallbackQueryHandler(customer.menu_categories_callback, pattern="^menu_categories$"))
    application.add_handler(CallbackQueryHandler(customer.category_items_callback, pattern="^cat_"))
    application.add_handler(CallbackQueryHandler(customer.item_detail_callback, pattern="^item_"))
    application.add_handler(CallbackQueryHandler(customer.add_to_cart_callback, pattern="^add_"))
    application.add_handler(CallbackQueryHandler(customer.view_cart_callback, pattern="^view_cart$"))
    application.add_handler(CallbackQueryHandler(customer.remove_from_cart_callback, pattern="^rm_"))
    application.add_handler(CallbackQueryHandler(customer.clear_cart_callback, pattern="^clear_cart$"))
    application.add_handler(CallbackQueryHandler(customer.shop_info_callback, pattern="^shop_info$"))

    # Listen for Photo Screenshots sent by Customers!
    application.add_handler(MessageHandler(filters.PHOTO, customer.receipt_photo_handler))

    # Checkout Callbacks
    application.add_handler(CallbackQueryHandler(customer.checkout_start_callback, pattern="^checkout_start$"))
    application.add_handler(CallbackQueryHandler(customer.checkout_type_callback, pattern="^checkout_type_"))
    application.add_handler(CallbackQueryHandler(customer.checkout_table_callback, pattern="^checkout_table_"))
    application.add_handler(CallbackQueryHandler(customer.checkout_notes_callback, pattern="^checkout_notes_"))
    application.add_handler(CallbackQueryHandler(customer.checkout_payment_callback, pattern="^checkout_pay_"))
    application.add_handler(CallbackQueryHandler(customer.confirm_final_order_callback, pattern="^confirm_final_order$"))

    # Admin Callbacks
    application.add_handler(CallbackQueryHandler(admin.owner_order_action_callback, pattern="^owner_"))
    application.add_handler(CallbackQueryHandler(admin.admin_command, pattern="^admin_panel$"))
    application.add_handler(CallbackQueryHandler(admin.admin_stats_callback, pattern="^admin_stats$"))
    application.add_handler(CallbackQueryHandler(admin.admin_active_orders_callback, pattern="^admin_active_orders$"))
    application.add_handler(CallbackQueryHandler(admin.admin_menu_manage_callback, pattern="^admin_menu_manage$"))
    application.add_handler(CallbackQueryHandler(admin.toggle_item_availability_callback, pattern="^toggle_avail_"))

    print("🚀 Bot initialized! Starting long-polling...")
    print("Press Ctrl+C to stop the bot.")
    application.run_polling()

if __name__ == "__main__":
    main()
