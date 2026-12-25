from db.supabase import supabase

def save_message(conversation_id: str, role: str, content: str):
    return supabase.table("messages").insert({
        "conversation_id": conversation_id,
        "role": role,
        "content": content
    }).execute()

def get_recent_messages(conversation_id:str):
    recent_messages = (supabase.table("messages").select("role, content").eq(
        "conversation_id", conversation_id).order("id", desc=True).limit(20).execute())
    return list(reversed(recent_messages.data))
    