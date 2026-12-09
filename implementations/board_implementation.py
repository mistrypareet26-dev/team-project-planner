import json
import uuid
from datetime import datetime
from pathlib import Path

from project_board_base import ProjectBoardBase
from storage.json_storage import load_data, save_data


class BoardImplementation(ProjectBoardBase):

    BOARDS_FILE = "boards.json"
    TASKS_FILE = "tasks.json"
    TEAMS_FILE = "teams.json"
    USERS_FILE = "users.json"


    OUT_DIR = Path(__file__).resolve().parent.parent / "out"

    MAX_NAME_LEN = 64
    MAX_DESCRIPTION_LEN = 128
    STATUSES = ("OPEN", "IN_PROGRESS", "COMPLETE")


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
    def _get_id(data, key, label):
        value = data.get(key)
        
        if not isinstance(value, str) or not value.strip():
            
            raise ValueError(f"{label} is required")
        
        return value

    @staticmethod
    def _find(items, item_id, label):
        for item in items:
            if item["id"] == item_id:
                
                return item
            
        raise ValueError(f"{label} not found")

    def _creation_time(self, data):
        
        if data.get("creation_time") is None:
            
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        return self._clean_str(data["creation_time"], "Creation time", 40)





    def create_board(self, request):
        data = self._parse(request)

        name = self._clean_str(data.get("name"), "Board name", self.MAX_NAME_LEN)
        
        description = self._clean_str(
            data.get("description"), "Description", self.MAX_DESCRIPTION_LEN,
            allow_empty=True,
        )
        
        team_id = self._get_id(data, "team_id", "Team ID")
        creation_time = self._creation_time(data)

        self._find(load_data(self.TEAMS_FILE), team_id, "Team")

        boards = load_data(self.BOARDS_FILE)
        if any(b["team_id"] == team_id and b["name"] == name for b in boards):
            raise ValueError(f"Board name '{name}' already exists for this team")

        board_id = "board_" + uuid.uuid4().hex
        boards.append({
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "status": "OPEN",
            "creation_time": creation_time,
            "end_time": None,
        })
        save_data(self.BOARDS_FILE, boards)
        
        return json.dumps({"id": board_id})
    
    
    
    def close_board(self, request):
        data = self._parse(request)
        board_id = self._get_id(data, "id", "Board ID")

        boards = load_data(self.BOARDS_FILE)
        board = self._find(boards, board_id, "Board")

        if board["status"] == "CLOSED":
            raise ValueError("Board is already closed")

        tasks = load_data(self.TASKS_FILE)
        pending = [t for t in tasks
                   if t["board_id"] == board_id and t["status"] != "COMPLETE"]
        if pending:
            raise ValueError(f"{len(pending)} tasks are not COMPLETE yet")

        board["status"] = "CLOSED"
        board["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_data(self.BOARDS_FILE, boards)
        return json.dumps({})
    
    
    
    
    def add_task(self, request):
        data = self._parse(request)

        board_id = self._get_id(data, "board_id", "Board ID")
        title = self._clean_str(data.get("title"), "Title", self.MAX_NAME_LEN)
        description = self._clean_str(
            data.get("description"), "Description", self.MAX_DESCRIPTION_LEN,
            allow_empty=True,
        )
        user_id = self._get_id(data, "user_id", "User ID")
        creation_time = self._creation_time(data)

        board = self._find(load_data(self.BOARDS_FILE), board_id, "Board")
        if board["status"] != "OPEN":
            raise ValueError("Tasks can only be added to an OPEN board")

        self._find(load_data(self.USERS_FILE), user_id, "User")
        team = self._find(load_data(self.TEAMS_FILE), board["team_id"], "Team")
        if user_id not in team["users"]:
            raise ValueError("User is not a member of the board's team")

        tasks = load_data(self.TASKS_FILE)
        if any(t["board_id"] == board_id and t["title"] == title for t in tasks):
            raise ValueError(f"Task title '{title}' already exists on this board")

        task_id = "task_" + uuid.uuid4().hex
        
        tasks.append({
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "status": "OPEN",
            "creation_time": creation_time,
        })
        save_data(self.TASKS_FILE, tasks)
        
        return json.dumps({"id": task_id})
    
    
    
    
    def update_task_status(self, request):
        data = self._parse(request)
        task_id = self._get_id(data, "id", "Task ID")

        status = data.get("status")
        if status not in self.STATUSES:
            raise ValueError(f"Status must be one of {', '.join(self.STATUSES)}")

        tasks = load_data(self.TASKS_FILE)
        task = self._find(tasks, task_id, "Task")

        board = self._find(load_data(self.BOARDS_FILE), task["board_id"], "Board")
        if board["status"] == "CLOSED":
            raise ValueError("Cannot change tasks on a closed board")

        task["status"] = status
        save_data(self.TASKS_FILE, tasks)
        return json.dumps({})
    
    
    
    
    
    def list_boards(self, request):
        data = self._parse(request)
        team_id = self._get_id(data, "id", "Team ID")

        self._find(load_data(self.TEAMS_FILE), team_id, "Team")

        response = [
            {"id": b["id"], "name": b["name"]}
            for b in load_data(self.BOARDS_FILE)
            if b["team_id"] == team_id and b["status"] == "OPEN"
        ]
        return json.dumps(response)

    
    def export_board(self, request):
        
        data = self._parse(request)
        board_id = self._get_id(data, "id", "Board ID")

        board = self._find(load_data(self.BOARDS_FILE), board_id, "Board")
        team = self._find(load_data(self.TEAMS_FILE), board["team_id"], "Team")
        users = {u["id"]: u for u in load_data(self.USERS_FILE)}
        tasks = [t for t in load_data(self.TASKS_FILE) if t["board_id"] == board_id]
        done = sum(1 for t in tasks if t["status"] == "COMPLETE")
        percent = int(done * 100 / len(tasks)) if tasks else 0
        
        
        lines = [
            "=" * 60,
            f"  BOARD: {board['name']}",
            "=" * 60,
            f"  Team     : {team['name']}",
            f"  Status   : {board['status']}",
            f"  Created  : {board['creation_time']}",
            ]
        
        
        if board.get("end_time"):
            lines.append(f"  Closed   : {board['end_time']}")
            
        lines.append(f"  Progress : {done}/{len(tasks)} done ({percent}%)")
        lines.append("")

        for status in ("OPEN", "IN_PROGRESS", "COMPLETE"):
            group = [t for t in tasks if t["status"] == status]
            lines.append(f"--- {status} ({len(group)}) ".ljust(60, "-"))
            for task in group:
                owner = users.get(task["user_id"], {}).get("display_name", "unknown user")
                lines.append(f"  * {task['title']}  ->  {owner}")
                if task.get("description"):
                    lines.append(f"      {task['description']}")
            lines.append("")

        self.OUT_DIR.mkdir(exist_ok=True)
        filename = f"{board_id}.txt"
        with open(self.OUT_DIR / filename, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))

        return json.dumps({"out_file": filename})
    
    
    