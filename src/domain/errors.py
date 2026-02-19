class DomainError(Exception):
    """Базовое доменное исключение."""


class EntityAlreadyExistsError(DomainError):
    """Уже существует."""


class EntityNotFoundError(DomainError):
    """Не найдено"""


class EntityUpdateError(DomainError):
    """Ошибка при обновлении данных"""


class EntityDeleteError(DomainError):
    """Ошибка при удалении."""