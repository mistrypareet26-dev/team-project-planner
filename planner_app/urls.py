from django.urls import path
from .views import make_view, users, teams, boards

urlpatterns = [
    
    path("users/create", make_view(users.create_user)),
    path("users/list", make_view(users.list_users, takes_request=False)),
    path("users/describe", make_view(users.describe_user)),
    path("users/update", make_view(users.update_user)),
    path("users/teams", make_view(users.get_user_teams)),

    
    path("teams/create", make_view(teams.create_team)),
    path("teams/list", make_view(teams.list_teams, takes_request=False)),
    path("teams/describe", make_view(teams.describe_team)),
    path("teams/update", make_view(teams.update_team)),
    path("teams/add_users", make_view(teams.add_users_to_team)),
    path("teams/remove_users", make_view(teams.remove_users_from_team)),
    path("teams/users", make_view(teams.list_team_users)),

    
    path("boards/create", make_view(boards.create_board)),
    path("boards/close", make_view(boards.close_board)),
    path("boards/list", make_view(boards.list_boards)),
    path("boards/export", make_view(boards.export_board)),
    path("tasks/add", make_view(boards.add_task)),
    path("tasks/update_status", make_view(boards.update_task_status)),
]