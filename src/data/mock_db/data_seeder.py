import os

from sqlalchemy import Engine, create_engine, text

dsn = (
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@"
        f"{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    )
engine = create_engine(dsn)


def seed_direct(engine: Engine) -> None:
    sql = """
    BEGIN;

    TRUNCATE TABLE stock_by_warehouses, products, product_models, orders 
    RESTART IDENTITY CASCADE;

    WITH inserted_models AS (
        INSERT INTO product_models (brand, model, description) VALUES
        ('Nike', 'Air Force 1 Low', 'Классика streetwear.'),
        ('Nike', 'Air Max 90', 'Икона беговых кроссовок.'),
        ('Nike', 'Dunk Low', 'Стильные lifestyle-кроссовки.'),
        ('Adidas', 'Ultraboost Light', 'Премиум беговые кроссовки.'),
        ('Adidas', 'Samba OG', 'Классика футзала и стритвира.'),
        ('Adidas', 'Gazelle', 'Ретро-стиль, комфорт на каждый день.'),
        ('Puma', 'RS-X3', 'Яркие lifestyle-кроссовки.'),
        ('Puma', 'Suede Classic', 'Классика 80-х.'),
        ('New Balance', '574 Core', 'Универсальные повседневные кроссовки.'),
        ('New Balance', '550', 'Ретро-баскетбольный стиль.'),
        ('New Balance', '990v6', 'Премиум беговые и повседневные.'),
        ('Vans', 'Old Skool', 'Классика скейт-культуры.'),
        ('Vans', 'Authentic', 'Минималистичные повседневные.'),
        ('Converse', 'Chuck 70 High', 'Высокие ретро-кеды.'),
        ('Converse', 'Run Star Hike', 'Кеды с тракторной подошвой.'),
        ('Reebok', 'Club C 85', 'Классические теннисные кроссовки.'),
        ('Asics', 'Gel-Kayano 14', 'Стабильные беговые кроссовки.'),
        ('Asics', 'Gel-1130', 'Ретро-беговые кроссовки.'),
        ('Balenciaga', 'Triple S', 'Массивные дизайнерские кроссовки.'),
        ('Balenciaga', 'Track 2', 'Футуристичные кроссовки.')
        RETURNING id, brand, model
    ),
    inserted_products AS (
        INSERT INTO products (article, size, color, price, model_id)
        SELECT 
            (
                m.brand || '-' || UPPER(REPLACE(m.model, ' ', '')
            ) || '-' || s.size)::varchar,
            s.size::float, 
            s.color::varchar, 
            s.price::integer, 
            m.id::integer
        FROM inserted_models m
        CROSS JOIN LATERAL (
            SELECT 
                (ARRAY[
                    38.0, 39.0, 40.5, 42.0, 43.5, 45.0
                ])[
                    floor(random() * 6 + 1)
                ]::float as size,
                (ARRAY[
                    'White', 'Black', 'Grey', 'Red', 'Blue'
                ])[
                    floor(random() * 5 + 1)
                ] as color,
                (80 + floor(random() * 200))::int as price
            FROM generate_series(1, 2)
        ) s
        RETURNING id
    )
    INSERT INTO stock_by_warehouses (product_id, warehouse, quantity)
    SELECT 
        p.id::integer, 
        w.name::varchar, 
        floor(random() * 15 + 1)::integer
    FROM inserted_products p
    CROSS JOIN (
        SELECT unnest(ARRAY[
            'Bishkek', 'Almaty', 'Tashkent', 'Dushanbe', 'Moscow'
        ]) as name
    ) w
    WHERE random() < 0.7;

    COMMIT;
    """
    with engine.begin() as conn:
        conn.execute(text(sql))
    print("Done. DB populated.")


if __name__ == "__main__":
    seed_direct(engine)