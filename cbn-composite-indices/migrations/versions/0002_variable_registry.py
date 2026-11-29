"""Create the database-backed index variable registry.

Revision ID: 0002_variable_registry
Revises: 0001_initial_schema
Create Date: 2026-11-29

The seed below is a snapshot of the reference indicator sets. Once applied,
the application reads index definitions and variables from these tables rather
than from the Python configuration module.
"""

import json

from alembic import op
import sqlalchemy as sa

revision = "0002_variable_registry"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


SEED = json.loads(
    r'''[
{"code": "BCI", "name": "Business Confidence Index", "kind": "quarterly", "description": "Composite of 18 QES business balances across five pillars: confidence and constraints, production and sales, investment and capacity, inventories, and expectations.", "period_col": "Quarter", "variables": [{"code": "B1", "label": "Business confidence (current)", "pillar": "A Confidence and constraints", "polarity": 1, "source": null, "position": 0}, {"code": "B2", "label": "Business situation vs last quarter", "pillar": "A Confidence and constraints", "polarity": 1, "source": null, "position": 1}, {"code": "B3", "label": "Assessment of general economic outlook", "pillar": "A Confidence and constraints", "polarity": 1, "source": null, "position": 2}, {"code": "B18", "label": "Weak demand cited as main constraint", "pillar": "A Confidence and constraints", "polarity": -1, "source": null, "position": 3}, {"code": "B4", "label": "Production volume", "pillar": "B Production and sales", "polarity": 1, "source": null, "position": 4}, {"code": "B5", "label": "Sales / turnover", "pillar": "B Production and sales", "polarity": 1, "source": null, "position": 5}, {"code": "B6", "label": "New orders / order books", "pillar": "B Production and sales", "polarity": 1, "source": null, "position": 6}, {"code": "B7", "label": "Profitability", "pillar": "B Production and sales", "polarity": 1, "source": null, "position": 7}, {"code": "B8", "label": "Export orders", "pillar": "B Production and sales", "polarity": 1, "source": null, "position": 8}, {"code": "B9", "label": "Capacity utilisation", "pillar": "C Investment and capacity", "polarity": 1, "source": null, "position": 9}, {"code": "B10", "label": "Capital expenditure", "pillar": "C Investment and capacity", "polarity": 1, "source": null, "position": 10}, {"code": "B11", "label": "Investment plans (12 months)", "pillar": "C Investment and capacity", "polarity": 1, "source": null, "position": 11}, {"code": "B12", "label": "Finished-goods stocks above normal", "pillar": "D Inventories", "polarity": -1, "source": null, "position": 12}, {"code": "B13", "label": "Raw-material stock adequacy", "pillar": "D Inventories", "polarity": 1, "source": null, "position": 13}, {"code": "B14", "label": "Expected production (3 months)", "pillar": "E Expectations", "polarity": 1, "source": null, "position": 14}, {"code": "B15", "label": "Expected orders / sales (3 months)", "pillar": "E Expectations", "polarity": 1, "source": null, "position": 15}, {"code": "B16", "label": "Expected business conditions (12 months)", "pillar": "E Expectations", "polarity": 1, "source": null, "position": 16}, {"code": "B17", "label": "Expected profitability (12 months)", "pillar": "E Expectations", "polarity": 1, "source": null, "position": 17}]},
{"code": "CCI", "name": "Credit Conditions Index", "kind": "quarterly", "description": "Composite of 18 credit indicators across five pillars: access and availability, cost of credit, credit growth and demand, financial stability, and borrower burden. Higher values mean easier credit.", "period_col": "Quarter", "variables": [{"code": "C1", "label": "Firms reporting easier access to finance", "pillar": "A Access and availability", "polarity": 1, "source": null, "position": 0}, {"code": "C2", "label": "Firms denied or discouraged from credit", "pillar": "A Access and availability", "polarity": -1, "source": null, "position": 1}, {"code": "C3", "label": "Households denied or discouraged from credit", "pillar": "A Access and availability", "polarity": -1, "source": null, "position": 2}, {"code": "C4", "label": "Firms reporting tighter collateral requirements", "pillar": "A Access and availability", "polarity": -1, "source": null, "position": 3}, {"code": "C5", "label": "Prime lending rate", "pillar": "B Cost of credit", "polarity": -1, "source": null, "position": 4}, {"code": "C6", "label": "Maximum lending rate", "pillar": "B Cost of credit", "polarity": -1, "source": null, "position": 5}, {"code": "C7", "label": "Lending-deposit rate spread", "pillar": "B Cost of credit", "polarity": -1, "source": null, "position": 6}, {"code": "C8", "label": "Firms reporting higher borrowing costs", "pillar": "B Cost of credit", "polarity": -1, "source": null, "position": 7}, {"code": "C9", "label": "Real private-sector credit growth (y/y)", "pillar": "C Credit growth and demand", "polarity": 1, "source": null, "position": 8}, {"code": "C10", "label": "New lending volume growth", "pillar": "C Credit growth and demand", "polarity": 1, "source": null, "position": 9}, {"code": "C11", "label": "Firms' credit demand balance", "pillar": "C Credit growth and demand", "polarity": 1, "source": null, "position": 10}, {"code": "C12", "label": "Households taking new loans", "pillar": "C Credit growth and demand", "polarity": 1, "source": null, "position": 11}, {"code": "C13", "label": "Non-performing loan ratio", "pillar": "D Financial stability", "polarity": -1, "source": null, "position": 12}, {"code": "C14", "label": "Banking-system liquidity ratio", "pillar": "D Financial stability", "polarity": 1, "source": null, "position": 13}, {"code": "C15", "label": "Capital adequacy ratio", "pillar": "D Financial stability", "polarity": 1, "source": null, "position": 14}, {"code": "C16", "label": "Household debt-service-to-income", "pillar": "E Borrower burden", "polarity": -1, "source": null, "position": 15}, {"code": "C17", "label": "Households in arrears", "pillar": "E Borrower burden", "polarity": -1, "source": null, "position": 16}, {"code": "C18", "label": "Firms with debt-servicing difficulty", "pillar": "E Borrower burden", "polarity": -1, "source": null, "position": 17}]},
{"code": "HFCI", "name": "Household Financial Conditions Index", "kind": "household", "description": "Composite of 18 IHFCS household indicators across five pillars: income and income stability, consumption, debt burden, savings and liquidity, and vulnerability and access. Estimated from survey microdata with design weights and reported as a national index by survey round.", "period_col": null, "variables": [{"code": "H1", "label": "Real household income growth", "pillar": "1 Income and income stability", "polarity": 1, "source": null, "position": 0}, {"code": "H2", "label": "Households reporting income decline", "pillar": "1 Income and income stability", "polarity": -1, "source": null, "position": 1}, {"code": "H3", "label": "Irregular or volatile income", "pillar": "1 Income and income stability", "polarity": -1, "source": null, "position": 2}, {"code": "H4", "label": "Multiple income sources", "pillar": "1 Income and income stability", "polarity": 1, "source": null, "position": 3}, {"code": "H5", "label": "Real consumption growth", "pillar": "2 Consumption", "polarity": 1, "source": null, "position": 4}, {"code": "H6", "label": "Food share of consumption", "pillar": "2 Consumption", "polarity": -1, "source": null, "position": 5}, {"code": "H7", "label": "Households cutting consumption", "pillar": "2 Consumption", "polarity": -1, "source": null, "position": 6}, {"code": "H8", "label": "Debt-to-income ratio", "pillar": "3 Debt burden", "polarity": -1, "source": null, "position": 7}, {"code": "H9", "label": "Debt-service-to-income ratio", "pillar": "3 Debt burden", "polarity": -1, "source": null, "position": 8}, {"code": "H10", "label": "Missed or late repayments (arrears)", "pillar": "3 Debt burden", "polarity": -1, "source": null, "position": 9}, {"code": "H11", "label": "Borrowing to meet basic needs", "pillar": "3 Debt burden", "polarity": -1, "source": null, "position": 10}, {"code": "H12", "label": "Savings rate", "pillar": "4 Savings and liquidity", "polarity": 1, "source": null, "position": 11}, {"code": "H13", "label": "Emergency buffer of 3+ months", "pillar": "4 Savings and liquidity", "polarity": 1, "source": null, "position": 12}, {"code": "H14", "label": "Unable to raise emergency funds", "pillar": "4 Savings and liquidity", "polarity": -1, "source": null, "position": 13}, {"code": "H15", "label": "Difficulty making ends meet", "pillar": "5 Vulnerability and access", "polarity": -1, "source": null, "position": 14}, {"code": "H16", "label": "Access to formal financial services", "pillar": "5 Vulnerability and access", "polarity": 1, "source": null, "position": 15}, {"code": "H17", "label": "Denied or discouraged from credit", "pillar": "5 Vulnerability and access", "polarity": -1, "source": null, "position": 16}, {"code": "H18", "label": "Expected financial situation (12 months)", "pillar": "5 Vulnerability and access", "polarity": 1, "source": null, "position": 17}]},
{"code": "IPI", "name": "Inflation Pressure Index", "kind": "quarterly", "description": "Composite of 18 inflation indicators across five pillars: input and cost pressures, pricing and pass-through, demand pressure, expectations, and external. Higher values mean more inflationary pressure.", "period_col": "Quarter", "variables": [{"code": "I1", "label": "Input cost balance", "pillar": "A Input and cost pressures", "polarity": 1, "source": null, "position": 0}, {"code": "I2", "label": "Wage cost growth balance", "pillar": "A Input and cost pressures", "polarity": 1, "source": null, "position": 1}, {"code": "I3", "label": "Imported input cost balance", "pillar": "A Input and cost pressures", "polarity": 1, "source": null, "position": 2}, {"code": "I4", "label": "Energy and fuel cost balance", "pillar": "A Input and cost pressures", "polarity": 1, "source": null, "position": 3}, {"code": "I5", "label": "Selling-price change balance", "pillar": "B Pricing and pass-through", "polarity": 1, "source": null, "position": 4}, {"code": "I6", "label": "Price-increase intentions (3 months)", "pillar": "B Pricing and pass-through", "polarity": 1, "source": null, "position": 5}, {"code": "I7", "label": "Firms passing on cost increases in full", "pillar": "B Pricing and pass-through", "polarity": 1, "source": null, "position": 6}, {"code": "I8", "label": "Firms discounting or cutting prices", "pillar": "B Pricing and pass-through", "polarity": -1, "source": null, "position": 7}, {"code": "I9", "label": "Capacity utilisation above normal", "pillar": "C Demand pressure", "polarity": 1, "source": null, "position": 8}, {"code": "I10", "label": "New orders / order backlog balance", "pillar": "C Demand pressure", "polarity": 1, "source": null, "position": 9}, {"code": "I11", "label": "Household real consumption growth", "pillar": "C Demand pressure", "polarity": 1, "source": null, "position": 10}, {"code": "I12", "label": "Households reporting higher food spending", "pillar": "C Demand pressure", "polarity": 1, "source": null, "position": 11}, {"code": "I13", "label": "Firms' inflation expectations", "pillar": "D Expectations", "polarity": 1, "source": null, "position": 12}, {"code": "I14", "label": "Households' inflation expectations (12 months)", "pillar": "D Expectations", "polarity": 1, "source": null, "position": 13}, {"code": "I15", "label": "Households' perceived current inflation", "pillar": "D Expectations", "polarity": 1, "source": null, "position": 14}, {"code": "I16", "label": "Firms expecting higher input costs (3 months)", "pillar": "D Expectations", "polarity": 1, "source": null, "position": 15}, {"code": "I17", "label": "Exchange-rate depreciation (y/y)", "pillar": "E External", "polarity": 1, "source": null, "position": 16}, {"code": "I18", "label": "Import price growth (y/y)", "pillar": "E External", "polarity": 1, "source": null, "position": 17}]},
{"code": "LMCI", "name": "Labour Market Conditions Index", "kind": "quarterly", "description": "Composite of 19 labour-market indicators from the QES and IHFCS across five pillars: employment and hiring, unemployment and underutilisation, wages and earnings, productivity and capacity, and job security and expectations.", "period_col": "Quarter", "variables": [{"code": "A1", "label": "Net employment balance", "pillar": "A: Employment and hiring", "polarity": 1, "source": "QES", "position": 0}, {"code": "A2", "label": "Employment growth (y/y)", "pillar": "A: Employment and hiring", "polarity": 1, "source": "QES", "position": 1}, {"code": "A3", "label": "Vacancy rate", "pillar": "A: Employment and hiring", "polarity": 1, "source": "QES", "position": 2}, {"code": "A4", "label": "Net hiring intentions", "pillar": "A: Employment and hiring", "polarity": 1, "source": "QES", "position": 3}, {"code": "A5", "label": "Separation (layoff) rate", "pillar": "A: Employment and hiring", "polarity": -1, "source": "QES", "position": 4}, {"code": "B1", "label": "Household unemployment rate", "pillar": "B: Unemployment and underutilisation", "polarity": -1, "source": "IHFCS", "position": 5}, {"code": "B2", "label": "Households with no employed member", "pillar": "B: Unemployment and underutilisation", "polarity": -1, "source": "IHFCS", "position": 6}, {"code": "B3", "label": "Underemployment rate", "pillar": "B: Unemployment and underutilisation", "polarity": -1, "source": "IHFCS", "position": 7}, {"code": "B4", "label": "Discouraged / willing-inactive share", "pillar": "B: Unemployment and underutilisation", "polarity": -1, "source": "IHFCS", "position": 8}, {"code": "C1", "label": "Nominal wage growth", "pillar": "C: Wages and earnings", "polarity": 1, "source": "QES", "position": 9}, {"code": "C2", "label": "Real wage growth", "pillar": "C: Wages and earnings", "polarity": 1, "source": "QES + CPI", "position": 10}, {"code": "C3", "label": "Real household labour income growth", "pillar": "C: Wages and earnings", "polarity": 1, "source": "IHFCS + CPI", "position": 11}, {"code": "C4", "label": "Households reporting job/wage income loss", "pillar": "C: Wages and earnings", "polarity": -1, "source": "IHFCS", "position": 12}, {"code": "D1", "label": "Output per employee growth", "pillar": "D: Productivity and capacity", "polarity": 1, "source": "QES", "position": 13}, {"code": "D2", "label": "Capacity utilisation", "pillar": "D: Productivity and capacity", "polarity": 1, "source": "QES", "position": 14}, {"code": "D3", "label": "Hours per employee", "pillar": "D: Productivity and capacity", "polarity": 1, "source": "QES", "position": 15}, {"code": "E1", "label": "Expected employment (next 12 months)", "pillar": "E: Job security and expectations", "polarity": 1, "source": "QES", "position": 16}, {"code": "E2", "label": "Workers fearing job loss", "pillar": "E: Job security and expectations", "polarity": -1, "source": "IHFCS", "position": 17}, {"code": "E3", "label": "Formal (written contract) employment share", "pillar": "E: Job security and expectations", "polarity": 1, "source": "IHFCS", "position": 18}]}
]'''
)


def upgrade():
    op.create_table(
        "index_definitions",
        sa.Column("code", sa.String(length=8), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("period_col", sa.String(length=64), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.CheckConstraint("kind IN ('quarterly', 'household')", name="ck_index_definitions_kind"),
        sa.PrimaryKeyConstraint("code", name="pk_index_definitions"),
    )
    op.create_index("ix_index_definitions_display_order", "index_definitions", ["display_order"])

    op.create_table(
        "index_variables",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("index_code", sa.String(length=8), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("pillar", sa.String(length=120), nullable=False),
        sa.Column("polarity", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=80), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("polarity IN (-1, 1)", name="ck_index_variables_polarity"),
        sa.ForeignKeyConstraint(
            ["index_code"],
            ["index_definitions.code"],
            name="fk_index_variables_index_code",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_index_variables"),
        sa.UniqueConstraint("index_code", "code", name="uq_index_variables_index_code_code"),
    )
    op.create_index("ix_index_variables_index_code_position", "index_variables", ["index_code", "position"])

    definition_table = sa.table(
        "index_definitions",
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("kind", sa.String),
        sa.column("description", sa.Text),
        sa.column("period_col", sa.String),
        sa.column("display_order", sa.Integer),
    )
    variable_table = sa.table(
        "index_variables",
        sa.column("index_code", sa.String),
        sa.column("code", sa.String),
        sa.column("label", sa.String),
        sa.column("pillar", sa.String),
        sa.column("polarity", sa.Integer),
        sa.column("source", sa.String),
        sa.column("position", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )

    definitions = []
    variables = []
    for order, item in enumerate(SEED):
        definitions.append(
            {
                "code": item["code"],
                "name": item["name"],
                "kind": item["kind"],
                "description": item["description"],
                "period_col": item["period_col"],
                "display_order": order,
            }
        )
        for variable in item["variables"]:
            variables.append(
                {
                    "index_code": item["code"],
                    "code": variable["code"],
                    "label": variable["label"],
                    "pillar": variable["pillar"],
                    "polarity": variable["polarity"],
                    "source": variable["source"],
                    "position": variable["position"],
                    "is_active": True,
                }
            )

    op.bulk_insert(definition_table, definitions)
    op.bulk_insert(variable_table, variables)


def downgrade():
    op.drop_index("ix_index_variables_index_code_position", table_name="index_variables")
    op.drop_table("index_variables")
    op.drop_index("ix_index_definitions_display_order", table_name="index_definitions")
    op.drop_table("index_definitions")
