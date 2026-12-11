"""测试数据工厂 —— 一键生成各种测试用数据"""
import random
import string
import uuid as _uuid
from datetime import datetime, timedelta
from faker import Faker


fake = Faker("zh_CN")   # 中文数据
_ALPHANUMERIC = string.ascii_letters + string.digits


def phone() -> str:
    return fake.phone_number()


def email() -> str:
    return fake.email()


def name() -> str:
    return fake.name()


def id_number() -> str:
    return fake.ssn(min_age=18, max_age=65)


def gen_uuid() -> str:
    return str(_uuid.uuid4())


def random_string(length: int = 8):
    return ''.join(random.choices(_ALPHANUMERIC, k=length))


def random_int(min_val: int = 0, max_val: int = 10000):
    return random.randint(min_val, max_val)


def random_bool() -> bool:
    return random.choice([True, False])


def random_choice(*items):
    return random.choice(items)


def timestamp(days_ago: int = 0) -> str:
    """ISO 格式时间戳"""
    return (datetime.now() - timedelta(days=days_ago)).isoformat()


def user_payload():
    """生成一个完整的用户对象"""
    return {
        "id": gen_uuid(),
        "name": name(),
        "phone": phone(),
        "email": email(),
        "age": random.randint(18, 60),
        "created_at": timestamp(random.randint(0, 365)),
    }


def batch(size: int, factory):
    """批量生成数据"""
    return [factory() for _ in range(size)]


# ── 向后兼容别名 ─────────────────────────

class DataGen:
    """静态方法集合 —— 向后兼容，新代码请直接用模块函数"""
    phone = staticmethod(phone)
    email = staticmethod(email)
    name = staticmethod(name)
    id_number = staticmethod(id_number)
    uuid = staticmethod(gen_uuid)
    random_string = staticmethod(random_string)
    random_int = staticmethod(random_int)
    random_bool = staticmethod(random_bool)
    random_choice = staticmethod(random_choice)
    timestamp = staticmethod(timestamp)
    user_payload = staticmethod(user_payload)
    batch = staticmethod(batch)


# ── 命令行用法 ─────────────────────────

if __name__ == "__main__":
    print("=== 测试数据生成器 ===\n")
    print("用户:", user_payload())
    print("手机:", phone())
    print("邮箱:", email())
    print("UUID:", gen_uuid())
    print("随机串:", random_string(12))
    print("\n批量生成 3 个用户:")
    for u in batch(3, user_payload):
        print(f"  {u}")
