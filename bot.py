import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.constants import ChatMemberStatus

# تنظیمات لاگ
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# توکن ربات
BOT_TOKEN = "8984882420:AAHYDqAb7ALY-S-HVPdnvUyi_QScojuXlgg"

# آیدی کانال
CHANNEL_USERNAME = "@signalbasketbal"

# دیکشنری برای ذخیره وضعیت کاربران
user_data = {}

async def check_channel_membership(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """بررسی عضویت کاربر در کانال"""
    try:
        chat_member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id
        )
        return chat_member.status in [ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
    except Exception as e:
        logger.error(f"Error checking membership: {e}")
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دستور /start"""
    logger.info(f"User {update.effective_user.id} started the bot")
    
    try:
        user_id = update.effective_user.id
        
        # بررسی عضویت در کانال
        is_member = await check_channel_membership(user_id, context)
        
        if not is_member:
            keyboard = [
                [InlineKeyboardButton("🔗 عضویت در کانال", url="https://t.me/signalbasketbal")],
                [InlineKeyboardButton("✅ تایید عضویت", callback_data="check_membership")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "👋 سلام!\n"
                "برای استفاده از ربات، لطفاً ابتدا در کانال ما عضو شوید.\n\n"
                "بعد از عضویت، روی دکمه 'تایید عضویت' کلیک کنید.",
                reply_markup=reply_markup
            )
        else:
            await show_language_selection(update, context)
            
    except Exception as e:
        logger.error(f"Error in start: {e}")
        await update.message.reply_text("❌ خطایی رخ داد. لطفاً دوباره تلاش کنید.")

async def check_membership_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """وقتی کاربر روی دکمه تایید عضویت کلیک کرد"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    is_member = await check_channel_membership(user_id, context)
    
    if is_member:
        await query.edit_message_text("✅ عضویت شما تایید شد!")
        await show_language_selection(update, context)
    else:
        await query.answer("❌ شما هنوز عضو کانال نشده‌اید! لطفاً ابتدا عضو شوید.", show_alert=True)

async def show_language_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش منوی انتخاب زبان"""
    user_id = update.effective_user.id
    user_data[user_id] = {'state': 'language'}
    
    keyboard = [
        [InlineKeyboardButton("🇮🇷 فارسی", callback_data="lang_fa")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await update.callback_query.message.reply_text(
            "🌐 لطفاً زبان خود را انتخاب کنید:\nPlease select your language:",
            reply_markup=reply_markup
        )
    else:
        await update.message.reply_text(
            "🌐 لطفاً زبان خود را انتخاب کنید:\nPlease select your language:",
            reply_markup=reply_markup
        )

async def language_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """وقتی کاربر زبان رو انتخاب کرد"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = query.data.split('_')[1]
    
    if user_id not in user_data:
        user_data[user_id] = {}
    user_data[user_id]['language'] = lang
    user_data[user_id]['state'] = 'phone'
    
    if lang == 'fa':
        text = "📱 لطفاً شماره تلفن خود را با استفاده از دکمه زیر ارسال کنید:"
        button_text = "📞 ارسال شماره تلفن"
    else:
        text = "📱 Please send your phone number using the button below:"
        button_text = "📞 Send Phone Number"
    
    keyboard = [[KeyboardButton(button_text, request_contact=True)]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
    
    await query.edit_message_text(text)
    await query.message.reply_text(text, reply_markup=reply_markup)

async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دریافت شماره تلفن کاربر"""
    user_id = update.effective_user.id
    phone_number = update.message.contact.phone_number
    
    if user_id not in user_data:
        user_data[user_id] = {}
    user_data[user_id]['phone'] = phone_number
    user_data[user_id]['state'] = 'menu'
    
    lang = user_data[user_id].get('language', 'fa')
    
    if lang == 'fa':
        welcome_text = (
            f"🎉 خوش آمدید!\n\n"
            f"📱 شماره شما: {phone_number}\n"
            f"✅ ثبت نام شما با موفقیت انجام شد.\n\n"
            f"🎯 منوی اصلی:"
        )
    else:
        welcome_text = (
            f"🎉 Welcome!\n\n"
            f"📱 Your phone: {phone_number}\n"
            f"✅ Registration successful.\n\n"
            f"🎯 Main Menu:"
        )
    
    await update.message.reply_text(welcome_text)
    await show_main_menu(update, context, lang)

async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str = 'fa'):
    """نمایش منوی اصلی"""
    if lang == 'fa':
        keyboard = [
            [InlineKeyboardButton("🛒 خرید اشتراک VIP", callback_data="buy_vip")],
            [InlineKeyboardButton("ℹ️ راهنما", callback_data="help")],
            [InlineKeyboardButton("👤 پروفایل من", callback_data="profile")]
        ]
        text = "🎯 لطفاً یکی از گزینه‌های زیر را انتخاب کنید:"
    else:
        keyboard = [
            [InlineKeyboardButton("🛒 Buy VIP Subscription", callback_data="buy_vip")],
            [InlineKeyboardButton("ℹ️ Help", callback_data="help")],
            [InlineKeyboardButton("👤 My Profile", callback_data="profile")]
        ]
        text = "🎯 Please select an option:"
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.callback_query:
        await update.callback_query.message.reply_text(text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(text, reply_markup=reply_markup)

async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت کلیک روی دکمه‌های منوی اصلی"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = user_data.get(user_id, {}).get('language', 'fa')
    
    if query.data == "buy_vip":
        if lang == 'fa':
            await query.edit_message_text("🛒 بخش خرید اشتراک VIP به زودی راه‌اندازی می‌شود...")
        else:
            await query.edit_message_text("🛒 VIP Subscription section coming soon...")
    
    elif query.data == "help":
        if lang == 'fa':
            await query.edit_message_text("ℹ️ راهنمای استفاده از ربات به زودی اضافه خواهد شد...")
        else:
            await query.edit_message_text("ℹ️ Bot usage guide will be added soon...")
    
    elif query.data == "profile":
        phone = user_data.get(user_id, {}).get('phone', 'ثبت نشده/Not registered')
        if lang == 'fa':
            await query.edit_message_text(f"👤 پروفایل شما:\n\n📱 شماره: {phone}")
        else:
            await query.edit_message_text(f"👤 Your Profile:\n\n📱 Phone: {phone}")

def main():
    """تابع اصلی"""
    print("Starting bot...")
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(check_membership_callback, pattern="check_membership"))
    app.add_handler(CallbackQueryHandler(language_selection_callback, pattern="^lang_"))
    app.add_handler(CallbackQueryHandler(main_menu_callback, pattern="^(buy_vip|help|profile)$"))
    app.add_handler(MessageHandler(filters.CONTACT, handle_contact))
    
    print("🤖 Bot is running on GitHub Codespaces!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
