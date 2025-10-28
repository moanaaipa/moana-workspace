from alembic import op
from sqlalchemy.sql import text
from datetime import datetime, timezone
import json

# Revision identifiers
revision = '903d67ecd809'
down_revision = '6d6cc8dc7f0a'
branch_labels = None
depends_on = None

def upgrade():
    # Prepare parameters
    created_at = datetime.now(timezone.utc)
    updated_at = created_at

    # Convert the features list to JSON
    features = json.dumps([
        'Quick answers to your research questions',
        'Basic document analysis',
        'PDF and text file support',
        'Simple link extraction',
    ])

    # Insert the default plan
    op.execute(
        text("""
        INSERT INTO plans (
            id, stripe_product_id, name, is_active, description, 
            shallow_search_limit, deep_search_limit, features, created_at, updated_at
        ) VALUES (
            :id, :stripe_product_id, :name, :is_active, :description, 
            :shallow_search_limit, :deep_search_limit, :features, :created_at, :updated_at
        )
        """).bindparams(
            id='default_plan_free',
            stripe_product_id='default_plan_free',  # Ensure non-null value
            name='Starter Searcher',
            is_active=True,
            description='Basic features to get you started.',
            shallow_search_limit=100,
            deep_search_limit=0,
            features=features,
            created_at=created_at,
            updated_at=updated_at
        )
    )

    # Insert the free price
    op.execute(
        text("""
        INSERT INTO prices (
            id, stripe_price_id, stripe_product_id, amount, currency, interval, 
            is_active, plan_id, created_at, updated_at
        ) VALUES (
            :id, :stripe_price_id, :stripe_product_id, :amount, :currency, :interval, 
            :is_active, :plan_id, :created_at, :updated_at
        )
        """).bindparams(
            id='default_price_free',
            stripe_price_id='default_price_free',
            stripe_product_id='default_plan_free',  # Add a valid product ID here
            amount=0,
            currency='USD',
            interval='month',
            is_active=True,
            plan_id='default_plan_free',
            created_at=created_at,
            updated_at=updated_at
        )
    )

def downgrade():
    op.execute(text("DELETE FROM prices WHERE id='default_price_free'"))
    op.execute(text("DELETE FROM plans WHERE id='default_plan_free'"))
