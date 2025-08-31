import random
import requests
import json
import os
from dotenv import load_dotenv
from uuid import uuid4
from utils import add_client_config, remove_client_config

load_dotenv()


class NodeSetup:
    """
    Class for managing Marzban nodes
    """

    def __init__(self, username: str, password: str, url: str) -> None:
        self.username = username
        self.password = password
        self.main_url = url
        self.auth_url = f"{self.main_url}/api/admin/token"
        self.node_url = f"{self.main_url}/api/node"
        self.nodes_url = f"{self.main_url}/api/nodes"
        self.user_url = f"{self.main_url}/api/user"
        self.token = ""

    def _auth(self) -> None:
        auth_data = {"username": self.username, "password": self.password}

        auth = requests.post(
            self.auth_url,
            data=auth_data,
            timeout=10,
        )
        if auth.status_code == 200:
            self.token = auth.json()["access_token"]
        else:
            raise Exception(f"Authentication failed: {auth.text}")

    def get_nodes(self) -> dict:
        nodes = requests.get(
            self.nodes_url,
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=10,
        )

        if nodes.status_code == 200:
            return nodes.json()
        elif nodes.status_code == 401:
            self._auth()
            return self.get_nodes()
        else:
            raise Exception(f"Nodes retrieval failed: {nodes.text}")

    def create_node(
        self, name: str, address: str, port: int, api_port: int, new_host: bool
    ) -> dict:
        node_data = {
            "add_as_new_host": "true" if new_host else "false",
            "address": address,
            "api_port": api_port,
            "name": name,
            "port": port,
            "usage_coefficient": 1,
        }
        node = requests.post(
            self.node_url,
            headers={"Authorization": f"Bearer {self.token}"},
            data=json.dumps(node_data),
            timeout=10,
        )
        if node.status_code == 200:
            return node.json()
        elif node.status_code == 401:
            self._auth()
            return self.create_node(name, address, port, api_port, new_host)
        else:
            raise Exception(f"Node creation failed: {node.text}")

    def delete_node(self, node_id: str) -> dict:
        node = requests.delete(
            f"{self.node_url}/{node_id}",
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=10,
        )
        if node.status_code == 200:
            return node.json()
        elif node.status_code == 401:
            self._auth()
            return self.delete_node(node_id)
        else:
            raise Exception(f"Node deletion failed: {node.text}")

    def get_user(self, username: str) -> dict:
        user = requests.get(
            f"{self.user_url}/{username}",
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=10,
        )
        if user.status_code == 200:
            return user.json()
        elif user.status_code == 401:
            self._auth()
            return self.get_user(username)
        else:
            raise Exception(f"User retrieval failed: {user.text}")

    def create_user(self, username: str) -> dict:
        client_uuid = str(uuid4())
        user_data = {
            "username": username + "-" + str(random.randint(1, 30)),
            "status": "active",
            "expire": 0,
            "data_limit": 0,
            "data_limit_reset_strategy": "no_reset",
            "proxies": {"vless": {"id": client_uuid}},
            "inbounds": {"vless": ["VLESS WS TLS"]},
            "note": "",
            "on_hold_timeout": 0,
            "on_hold_expire_duration": 0,
            "next_plan": {
                "add_remaining_traffic": False,
                "data_limit": 0,
                "expire": 0,
                "fire_on_either": False,
            },
        }
        user = requests.post(
            f"{self.user_url}",
            headers={"Authorization": f"Bearer {self.token}"},
            data=json.dumps(user_data),
            timeout=10,
        )
        if user.status_code == 200:
            resp = user.json()
            add_client_config(resp["proxies"]["vless"]["id"])
            return resp
        elif user.status_code == 401:
            self._auth()
            return self.create_user(username)
        else:
            raise Exception(f"User creation failed: {user.text}")

    def delete_user(self, username: str) -> dict:
        client_uuid = self.get_user(username)["proxies"]["vless"]["id"]
        user = requests.delete(
            f"{self.user_url}/{username}",
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=10,
        )
        if user.status_code == 200:
            remove_client_config(client_uuid)
            return user.json()
        elif user.status_code == 401:
            self._auth()
            return self.delete_user(username)
        else:
            raise Exception(f"User deletion failed: {user.text}")


if __name__ == "__main__":
    node = NodeSetup(
        os.getenv("MARZBAN_USERNAME"),
        os.getenv("MARZBAN_PASSWORD"),
        os.getenv("MARZBAN_URL"),
    )
    print(node.create_user("test12"))
