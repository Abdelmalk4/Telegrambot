"""
Access control service for managing channel/group access.
"""

import json
from typing import List, Tuple
from telegram import Bot
from telegram.error import TelegramError

from database.repository import repo
from database.models import Subscriber, ResourceType, Plan, SubscriberStatus
from datetime import datetime


async def grant_access_to_subscriber(subscriber: Subscriber, bot: Bot) -> List[Tuple[str, str]]:
    """
    Grant access to all enabled channels/groups for a subscriber.
    
    Returns list of (resource_name, invite_link) tuples.
    """
    links = []
    
    # Get enabled channels/groups from settings
    channels_json = repo.get_setting("channels_groups")
    
    if not channels_json:
        return links
    
    try:
        channels = json.loads(channels_json)
    except json.JSONDecodeError:
        return links
    
    for channel in channels:
        if not channel.get("enabled", True):
            continue
        
        chat_id = channel.get("id")
        name = channel.get("name", "Premium Channel")
        resource_type = ResourceType.CHANNEL if channel.get("type") == "channel" else ResourceType.GROUP
        
        if not chat_id:
            continue
        
        try:
            # Check if user is already a member
            is_member = await check_membership(bot, chat_id, subscriber.user_id)
            
            if is_member:
                links.append((name, "#ALREADY_MEMBER"))
                continue
                
            # Generate unique invite link
            invite_link = await bot.create_chat_invite_link(
                chat_id=chat_id,
                member_limit=1,  # Single use
                expire_date=None,  # Will set expiry via parameter if supported
                creates_join_request=False
            )
            
            link_url = invite_link.invite_link
            
            # Record access grant
            repo.create_access_grant(
                subscriber_id=subscriber.id,
                resource_type=resource_type,
                resource_id=str(chat_id),
                resource_name=name,
                invite_link=link_url
            )
            
            links.append((name, link_url))
            
        except TelegramError as e:
            # Log error but continue with other channels
            print(f"Error creating invite for {name}: {e}")
            continue
    
    return links


async def revoke_subscriber_access(subscriber: Subscriber, bot: Bot) -> List[str]:
    """
    Revoke access from all channels/groups for a subscriber.
    Checks both recorded grants and all currently enabled channels as a safety net.
    
    Returns list of resource names where access was revoked.
    """
    revoked = []
    
    # 1. Get all recorded access grants for this subscriber
    grants = repo.get_subscriber_access_grants(subscriber.id)
    chat_ids_map = {grant.resource_id: grant.resource_name for grant in grants}
    
    # 2. Add all currently enabled channels from settings (Safety net)
    channels_json = repo.get_setting("channels_groups")
    if channels_json:
        try:
            channels = json.loads(channels_json)
            for ch in channels:
                chat_id = ch.get("id")
                if chat_id:
                    chat_id_str = str(chat_id)
                    # Only add if not already in the list
                    if chat_id_str not in chat_ids_map:
                        chat_ids_map[chat_id_str] = ch.get("name", "Unknown Resource")
        except json.JSONDecodeError:
            pass
    
    # 3. Process each unique chat ID
    for chat_id, resource_name in chat_ids_map.items():
        try:
            # 1. Revoke any invite links associated with this chat for this user
            relevant_grants = [g for g in grants if g.resource_id == chat_id]
            for g in relevant_grants:
                if g.invite_link:
                    try:
                        await bot.revoke_chat_invite_link(chat_id=chat_id, invite_link=g.invite_link)
                        print(f"DEBUG: Revoked invite link {g.invite_link} for chat {chat_id}")
                    except TelegramError as e:
                        # Link might already be revoked or expired
                        print(f"DEBUG: Could not revoke invite link {g.invite_link}: {e}")
                
                # Update grant record in DB
                repo.revoke_access_grant(g.id)

            # 2. Ban (kick) user from channel/group
            await bot.ban_chat_member(
                chat_id=chat_id,
                user_id=subscriber.user_id,
                revoke_messages=False
            )
            
            # Immediately unban so they can rejoin later if they renew
            await bot.unban_chat_member(
                chat_id=chat_id,
                user_id=subscriber.user_id,
                only_if_banned=True
            )
            
            revoked.append(resource_name)
            print(f"DEBUG: Successfully revoked/kicked {subscriber.user_id} from {resource_name} ({chat_id})")
            
        except TelegramError as e:
            # Log error but continue with other channels
            print(f"DEBUG: Error revoking access from {resource_name} ({chat_id}): {e}")
            continue
    
    return revoked


async def check_membership(bot: Bot, chat_id: int, user_id: int) -> bool:
    """
    Check if user is a member of a chat.
    """
    try:
        member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        # Log status for debugging
        print(f"DEBUG: Membership check for user {user_id} in {chat_id}: status={member.status}")
        return member.status in ["member", "administrator", "creator", "restricted"]
    except TelegramError as e:
        print(f"DEBUG: Membership check for user {user_id} in {chat_id} failed: {e}")
        return False


async def refresh_access_links(subscriber: Subscriber, bot: Bot) -> List[Tuple[str, str]]:
    """
    Generate fresh invite links for an active subscriber.
    Use when subscriber requests /join.
    """
    # First revoke old links (they're single-use anyway)
    grants = repo.get_subscriber_access_grants(subscriber.id)
    for grant in grants:
        if not grant.joined and grant.invite_link:
            # Link wasn't used, revoke it in Telegram and DB
            try:
                await bot.revoke_chat_invite_link(chat_id=grant.resource_id, invite_link=grant.invite_link)
            except TelegramError:
                pass
            repo.revoke_access_grant(grant.id)
    
    # Generate new links
    return await grant_access_to_subscriber(subscriber, bot)

async def activate_subscription(subscriber: Subscriber, plan: Plan, bot: Bot) -> datetime:
    """
    High-level service to activate a subscription.
    Handles DB update, link generation, and notification.
    """
    from utils.messages import Messages
    
    # 1. Update DB and calculate expiry
    updated_subscriber = repo.activate_subscription(subscriber.id, plan)
    
    # 2. Grant access (generate links)
    links = await grant_access_to_subscriber(updated_subscriber, bot)
    
    # 3. Notify subscriber
    try:
        notification = Messages.approval_notification(
            plan, updated_subscriber.subscription_expiry, links
        )
        await bot.send_message(
            chat_id=updated_subscriber.user_id,
            text=notification,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"DEBUG: Error notifying subscriber {updated_subscriber.user_id}: {e}")
        
    return updated_subscriber.subscription_expiry
