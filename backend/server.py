from fastapi import FastAPI, APIRouter, BackgroundTasks, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio

from discord_bot_service import discord_bot_service
from hazard_service import hazard_service


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

# Discord Bot Models
class BotConfig(BaseModel):
    token: str
    channel_name: str = "testata"
    channel_count: int = 50
    reminder_message: str = "⚠️ **TESTATA REMINDER** ⚠️"

class BotStatus(BaseModel):
    is_running: bool
    config: dict

# Hazard Models
class NukeAccountRequest(BaseModel):
    token: str
    server_name: str
    message: str

class UnfriendRequest(BaseModel):
    token: str

class DeleteServersRequest(BaseModel):
    token: str

class SpamServersRequest(BaseModel):
    token: str
    server_name: str
    count: int

class DeleteDMsRequest(BaseModel):
    token: str

class MassDMRequest(BaseModel):
    token: str
    message: str

class SeizureModeRequest(BaseModel):
    token: str
    duration: int = 60

class AccountInfoRequest(BaseModel):
    token: str

class TokenLoginRequest(BaseModel):
    token: str

class BlockFriendsRequest(BaseModel):
    token: str

class ProfileChangerRequest(BaseModel):
    token: str
    bio: Optional[str] = None
    display_name: Optional[str] = None

class TokenDisableRequest(BaseModel):
    token: str

class TokenGrabberRequest(BaseModel):
    webhook: str
    filename: str = "grabber"

class QRGrabberRequest(BaseModel):
    webhook: str

class MassReportRequest(BaseModel):
    token: str
    user_id: str
    guild_id: str
    channel_id: str
    message_id: str
    reason: str

class GroupChatSpamRequest(BaseModel):
    token: str
    group_id: str
    message: str
    count: int

class WebhookDestroyerRequest(BaseModel):
    webhook: str
    message: str
    count: int = 100

class ThemeConfig(BaseModel):
    theme: str

# Basic routes
@api_router.get("/")
async def root():
    return {"message": "Discord Bot Dashboard API"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

# Discord Bot Routes
@api_router.post("/bot/start")
async def start_bot(config: BotConfig, background_tasks: BackgroundTasks):
    """Start Discord bot"""
    if discord_bot_service.is_running:
        raise HTTPException(status_code=400, detail="Bot già in esecuzione")
    
    async def run_bot():
        try:
            await discord_bot_service.start(
                config.token,
                config.channel_name,
                config.channel_count,
                config.reminder_message
            )
        except Exception as e:
            print(f"Errore bot: {e}")
    
    background_tasks.add_task(run_bot)
    return {"message": "Bot avviato", "success": True}

@api_router.post("/bot/stop")
async def stop_bot():
    """Stop Discord bot"""
    if not discord_bot_service.is_running:
        raise HTTPException(status_code=400, detail="Bot non in esecuzione")
    
    await discord_bot_service.stop()
    return {"message": "Bot fermato", "success": True}

@api_router.get("/bot/status", response_model=BotStatus)
async def get_bot_status():
    """Get bot status"""
    return discord_bot_service.get_status()

# Hazard Routes
@api_router.post("/hazard/nuke-account")
async def nuke_account(request: NukeAccountRequest):
    """Nuke Discord account"""
    result = await hazard_service.nuke_account(request.token, request.server_name, request.message)
    return result

@api_router.post("/hazard/unfriend-all")
async def unfriend_all(request: UnfriendRequest):
    """Unfriend all friends"""
    result = await hazard_service.unfriend_all(request.token)
    return result

@api_router.post("/hazard/delete-leave-servers")
async def delete_leave_servers(request: DeleteServersRequest):
    """Delete and leave all servers"""
    result = await hazard_service.delete_leave_servers(request.token)
    return result

@api_router.post("/hazard/spam-create-servers")
async def spam_create_servers(request: SpamServersRequest):
    """Spam create new servers"""
    result = await hazard_service.spam_create_servers(request.token, request.server_name, request.count)
    return result

@api_router.post("/hazard/delete-dms")
async def delete_dms(request: DeleteDMsRequest):
    """Delete all DM history"""
    result = await hazard_service.delete_dms(request.token)
    return result

@api_router.post("/hazard/mass-dm")
async def mass_dm(request: MassDMRequest):
    """Send mass DMs"""
    result = await hazard_service.mass_dm(request.token, request.message)
    return result

@api_router.post("/hazard/seizure-mode")
async def seizure_mode(request: SeizureModeRequest):
    """Enable seizure mode"""
    result = await hazard_service.seizure_mode(request.token, request.duration)
    return result

@api_router.post("/hazard/account-info")
async def account_info(request: AccountInfoRequest):
    """Get account information"""
    result = await hazard_service.get_account_info(request.token)
    return result

@api_router.post("/hazard/token-login")
async def token_login(request: TokenLoginRequest):
    """Login to account"""
    result = await hazard_service.token_login(request.token)
    return result

@api_router.post("/hazard/block-friends")
async def block_friends(request: BlockFriendsRequest):
    """Block all friends"""
    result = await hazard_service.block_friends(request.token)
    return result

@api_router.post("/hazard/profile-changer")
async def profile_changer(request: ProfileChangerRequest):
    """Change profile settings"""
    result = await hazard_service.profile_changer(request.token, request.bio, request.display_name)
    return result

@api_router.post("/hazard/token-disable")
async def token_disable(request: TokenDisableRequest):
    """Disable token"""
    result = await hazard_service.disable_token(request.token)
    return result

@api_router.post("/hazard/create-token-grabber")
async def create_token_grabber(request: TokenGrabberRequest):
    """Create token grabber"""
    result = await hazard_service.create_token_grabber(request.webhook, request.filename)
    return result

@api_router.post("/hazard/qr-grabber")
async def qr_grabber(request: QRGrabberRequest):
    """QR Code grabber"""
    result = await hazard_service.qr_grabber(request.webhook)
    return result

@api_router.post("/hazard/mass-report")
async def mass_report(request: MassReportRequest):
    """Mass report"""
    result = await hazard_service.mass_report(
        request.token, request.user_id, request.guild_id,
        request.channel_id, request.message_id, request.reason
    )
    return result

@api_router.post("/hazard/groupchat-spam")
async def groupchat_spam(request: GroupChatSpamRequest):
    """Groupchat spammer"""
    result = await hazard_service.groupchat_spammer(request.token, request.group_id, request.message, request.count)
    return result

@api_router.post("/hazard/webhook-destroyer")
async def webhook_destroyer(request: WebhookDestroyerRequest):
    """Webhook destroyer"""
    result = await hazard_service.webhook_destroyer(request.webhook, request.message, request.count)
    return result

# Theme management
@api_router.post("/theme/set")
async def set_theme(config: ThemeConfig):
    """Set dashboard theme"""
    theme_file = os.path.join(ROOT_DIR, ".dashboard_theme")
    with open(theme_file, 'w') as f:
        f.write(config.theme)
    return {"success": True, "theme": config.theme}

@api_router.get("/theme/get")
async def get_theme():
    """Get current theme"""
    theme_file = os.path.join(ROOT_DIR, ".dashboard_theme")
    if os.path.exists(theme_file):
        with open(theme_file, 'r') as f:
            theme = f.read().strip()
    else:
        theme = "hazardous"
    return {"theme": theme}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()