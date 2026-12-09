import json
import uuid
from datetime import datetime

from user_base import UserBase
from storage.json_storage import load_data, save_data


class UserImplementation(UserBase):

    USERS_FILE = "users.json"
    TEAMS_FILE = "teams.json"

    MAX_NAME_LEN = 64
    MAX_DISPLAY_NAME_CREATE = 64
    MAX_DISPLAY_NAME_UPDATE = 128

    @staticmethod
    def _parse(request):

        try:
            data = json.loads(request)
            
        except (json.JSONDecodeError, TypeError):
            raise ValueError("Request must be a valid JSON string") from None
        
        
        if not isinstance(data, dict):
            raise ValueError("Request must be a JSON object")
        
        
        return data

    @staticmethod
    def _clean_str(value, label, max_len):
  
        if not isinstance(value, str):
            raise ValueError(f"{label} must be a string")
        
        value = value.strip()
        
        if not value:
            raise ValueError(f"{label} cannot be empty")
        
        if len(value) > max_len:
            raise ValueError(f"{label} must be {max_len} characters or fewer")
        
        return value

    @staticmethod
    def _get_id(data):

        user_id = data.get("id")
        
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("User ID is required")
        
        
        return user_id

    @staticmethod
    def _find_user(users, user_id):

        for user in users:
            if user["id"] == user_id:
                
                return user
            
        raise ValueError("User not found")






    def create_user(self, request):
        data = self._parse(request)

        name = self._clean_str(data.get("name"), "Name", self.MAX_NAME_LEN)
        display_name = self._clean_str(
            data.get("display_name"), "Display name", self.MAX_DISPLAY_NAME_CREATE
        )

        users = load_data(self.USERS_FILE)

   
        if any(user["name"] == name for user in users):
            raise ValueError(f"User name '{name}' already exists")

        user_id = "user_" + uuid.uuid4().hex
        users.append({
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        save_data(self.USERS_FILE, users)

        return json.dumps({"id": user_id})
    
    
    

    def list_users(self):
        users = load_data(self.USERS_FILE)
        
        response = [
            {
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"],
            }
            for user in users
        ]
        return json.dumps(response)
    
    
    

    def describe_user(self, request):
        data = self._parse(request)
        user_id = self._get_id(data)

        user = self._find_user(load_data(self.USERS_FILE), user_id)


        return json.dumps({
            "name": user["name"],
            "description": user["display_name"],
            "creation_time": user["creation_time"],
        })
        
        
        
        

    def update_user(self, request):
        data = self._parse(request)
        user_id = self._get_id(data)

        updates = data.get("user")
        
        if not isinstance(updates, dict):
            
            raise ValueError("'user' must be a JSON object")

        display_name = self._clean_str(
            updates.get("display_name"), "Display name", self.MAX_DISPLAY_NAME_UPDATE
        )


        new_name = None
        if "name" in updates:
            new_name = self._clean_str(updates["name"], "Name", self.MAX_NAME_LEN)

        users = load_data(self.USERS_FILE)
        
        user = self._find_user(users, user_id)

        if new_name is not None and new_name != user["name"]:
            raise ValueError("User name cannot be updated")

        user["display_name"] = display_name
        save_data(self.USERS_FILE, users)

        return json.dumps({})
    
    
    
    

    def get_user_teams(self, request):
        data = self._parse(request)
        user_id = self._get_id(data)

        self._find_user(load_data(self.USERS_FILE), user_id) 

        teams = load_data(self.TEAMS_FILE)
        
        response = [
            {
                "name": team["name"],
                "description": team.get("description", ""),
                "creation_time": team["creation_time"],
            }
            for team in teams
            if user_id in team.get("users", [])
        ]
        
        return json.dumps(response)