import json
import uuid
from datetime import datetime

from team_base import TeamBase
from storage.json_storage import load_data, save_data


class TeamImplementation(TeamBase):

    TEAMS_FILE = "teams.json"
    USERS_FILE = "users.json"
    MAX_NAME_LEN = 64
    MAX_DESCRIPTION_LEN = 128
    MAX_TEAM_USERS = 50
    
    
    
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
    def _clean_str(value, label, max_len, allow_empty=False):

        if not isinstance(value, str):
            raise ValueError(f"{label} must be a string")
        
        value = value.strip()
        
        if not value and not allow_empty:
            raise ValueError(f"{label} cannot be empty")
        
        if len(value) > max_len:
            raise ValueError(f"{label} must be {max_len} characters or fewer")
        
        return value

    @staticmethod
    def _get_id(data, label):
  
        value = data.get("id")
        
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} is required")
        
        return value

    @staticmethod
    def _clean_user_list(data):

        users = data.get("users")
        
        if not isinstance(users, list) or not users:
            raise ValueError("'users' must be a non-empty list")
        
        if len(users) > TeamImplementation.MAX_TEAM_USERS:
            raise ValueError(
                f"Cannot process more than {TeamImplementation.MAX_TEAM_USERS} users at once"
            )
            
        for user_id in users:
            if not isinstance(user_id, str) or not user_id.strip():
                raise ValueError("Every user id must be a non-empty string")
            
        return list(dict.fromkeys(users)) 

    @staticmethod
    def _find_team(teams, team_id):
        for team in teams:
            if team["id"] == team_id:
                
                return team
            
        raise ValueError("Team not found")

    def _user_ids(self):
       
        return {user["id"] 
                for user in load_data(self.USERS_FILE)}
        
        
    
    def create_team(self, request):
        
        data = self._parse(request)

        name = self._clean_str(data.get("name"), "Team name", self.MAX_NAME_LEN)
        
        description = self._clean_str(
            data.get("description"), "Description", self.MAX_DESCRIPTION_LEN,
            allow_empty=True,
        )
        
        admin = self._clean_str(data.get("admin"), "Admin", 200)

        if admin not in self._user_ids():
            raise ValueError("Admin user not found")

        teams = load_data(self.TEAMS_FILE)

        if any(team["name"] == name for team in teams):
            raise ValueError(f"Team name '{name}' already exists")

        team_id = "team_" + uuid.uuid4().hex
        teams.append({
            "id": team_id,
            "name": name,
            "description": description,
            "admin": admin,
            "users": [admin],  
            "creation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        save_data(self.TEAMS_FILE, teams)

        return json.dumps({"id": team_id})
    
    
    
    
    def list_teams(self):
        teams = load_data(self.TEAMS_FILE)
        response = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"],
            }
            for team in teams
        ]
        return json.dumps(response)
    
    
    

    def describe_team(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "Team ID")

        team = self._find_team(load_data(self.TEAMS_FILE), team_id)

        return json.dumps({
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"],
        })
        
        
        

    def update_team(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "Team ID")

        updates = data.get("team")
        if not isinstance(updates, dict) or not updates:
            raise ValueError("'team' must be a non-empty JSON object")

        new_name = new_description = new_admin = None
        if "name" in updates:
            new_name = self._clean_str(updates["name"], "Team name", self.MAX_NAME_LEN)
        if "description" in updates:
            new_description = self._clean_str(
                updates["description"], "Description", self.MAX_DESCRIPTION_LEN,
                allow_empty=True,
            )
        if "admin" in updates:
            new_admin = self._clean_str(updates["admin"], "Admin", 200)


        teams = load_data(self.TEAMS_FILE)
        team = self._find_team(teams, team_id)

        if new_name is not None:
    
            if any(t["name"] == new_name and t["id"] != team_id for t in teams):
                raise ValueError(f"Team name '{new_name}' already exists")
            team["name"] = new_name

        if new_description is not None:
            team["description"] = new_description

        if new_admin is not None:
            if new_admin not in self._user_ids():
                raise ValueError("Admin user not found")
            team["admin"] = new_admin
            if new_admin not in team["users"]:
                team["users"].append(new_admin) 

        save_data(self.TEAMS_FILE, teams)
        return json.dumps({})
    
    
    

    def add_users_to_team(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "Team ID")
        new_users = self._clean_user_list(data)

      
        existing = self._user_ids()
        for user_id in new_users:
            if user_id not in existing:
                raise ValueError(f"User '{user_id}' not found")

        teams = load_data(self.TEAMS_FILE)
        team = self._find_team(teams, team_id)


        to_add = [u for u in new_users if u not in team["users"]]

        if len(team["users"]) + len(to_add) > self.MAX_TEAM_USERS:
            raise ValueError(f"A team can have at most {self.MAX_TEAM_USERS} users")

        team["users"].extend(to_add)
        save_data(self.TEAMS_FILE, teams)
        
        return json.dumps({})
    
    
    

    def remove_users_from_team(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "Team ID")
        remove_users = self._clean_user_list(data)

        teams = load_data(self.TEAMS_FILE)
        team = self._find_team(teams, team_id)

        if team["admin"] in remove_users:
            raise ValueError("The team admin cannot be removed from the team")

        team["users"] = [u for u in team["users"] if u not in remove_users]
        save_data(self.TEAMS_FILE, teams)
        return json.dumps({})




    def list_team_users(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "Team ID")

        team = self._find_team(load_data(self.TEAMS_FILE), team_id)

 
        users_by_id = {u["id"]: u for u in load_data(self.USERS_FILE)}

        response = [
            {
                "id": user_id,
                "name": users_by_id[user_id]["name"],
                "display_name": users_by_id[user_id]["display_name"],
            }
            for user_id in team["users"]
            if user_id in users_by_id
        ]
        return json.dumps(response)
    


    