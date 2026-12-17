import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl
    import altair as alt
    import os
    import requests
    from dotenv import load_dotenv

    load_dotenv()
    return alt, duckdb, load_dotenv, mo, os, pl, requests


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        # Territory Contract Triage

        Pick a stage below to see a ranked list of accounts in that stage for
        this territory, then select one account to draft a ready-to-send
        outreach email from its notes.
        """
    )
    return


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "db" / "database.duckdb"

    def ask(sql):
        with duckdb.connect(database, read_only=True) as _con:
            return _con.sql(sql).pl()

    return ask, database


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        ## 1. Pick a stage

        Choose which group of accounts to work: renewing soon, already lapsed, or never had a contract at all.
        """
    )
    return


@app.cell
def _(mo):
    stage_picker = mo.ui.dropdown(
        options=["Expiring Soon", "Lapsed", "New Business"],
        value="Expiring Soon",
        label="Stage",
    )
    stage_picker
    return (stage_picker,)


@app.cell
def _(ask, stage_picker):
    board_df = ask(f"""
        SELECT
            ContractID, CustomerName, City, State, Model, Category,
            ContactFirstName, ContactLastName, ContactTitle,
            Tier, ContractStart, ContractEnd, AnnualValue, Notes
        FROM account_board
        WHERE Stage = '{stage_picker.value}'
        ORDER BY AnnualValue DESC NULLS LAST
    """)
    board_df
    return (board_df,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        ## 2. Accounts in this stage

        Every account in that stage for this territory, ranked by estimated annual value so the biggest opportunities sort to the top.
        """
    )
    return


@app.cell
def _(board_df, mo):
    account_table = mo.ui.table(board_df, selection="single", page_size=15)
    account_table
    return (account_table,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        ## 3. Value by account

        The same accounts as a quick visual, so you can spot the highest-value opportunities at a glance.
        """
    )
    return


@app.cell
def _(alt, board_df, mo, stage_picker):
    value_chart = mo.ui.altair_chart(
        alt.Chart(board_df.to_pandas())
        .mark_bar()
        .encode(
            x=alt.X("AnnualValue:Q", title="Estimated annual value ($)"),
            y=alt.Y("CustomerName:N", sort="-x", title="Customer"),
            tooltip=["CustomerName", "Model", "Tier", "AnnualValue"],
        )
        .properties(title=f"{stage_picker.value}: estimated annual value by account")
    )
    value_chart
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        ## 4. Draft an outreach email

        Select one row in the table above, then click the button to have AI
        draft a ready-to-send email using that account's notes.
        """
    )
    return


@app.cell
def _(account_table, mo):
    mo.stop(
        len(account_table.value) == 0,
        mo.md("*Select a row in the table above to continue.*"),
    )
    selected = account_table.value.row(0, named=True)
    selected
    return (selected,)


@app.cell
def _(mo):
    draft_button = mo.ui.run_button(label="Draft outreach email")
    draft_button
    return (draft_button,)


@app.cell
def _(draft_button, mo, os, requests, selected):
    def draft_email(row):
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            return "Set OPENROUTER_API_KEY (locally in .env, or in Render's Environment settings) to enable this step."

        contact_name = f"{row['ContactFirstName'] or ''} {row['ContactLastName'] or ''}".strip()
        contact_line = (
            f"{contact_name}, {row['ContactTitle']}" if contact_name else "no contact on file"
        )

        prompt = (
            f"Customer: {row['CustomerName']} ({row['City']}, {row['State']})\n"
            f"Contact: {contact_line}\n"
            f"Instrument: {row['Model']} ({row['Category']})\n"
            f"Current/likely tier: {row['Tier'] or 'none yet (off-contract)'}\n"
            f"Estimated annual value: ${row['AnnualValue']:,.2f}\n"
            f"Rep notes: {row['Notes']}\n"
        )
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "deepseek/deepseek-v4.1-flash-1017",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a service sales rep's assistant at a lab-instrument "
                            "service company. Draft a short, friendly, professional outreach "
                            "email (120-180 words) to the lab contact about their instrument "
                            "service contract. If a contact name is given, open by addressing "
                            "them by first name, and work their title in naturally if it helps "
                            "the message land with the right person (for example, confirming "
                            "they are still the right contact if the notes suggest contact "
                            "info may be outdated). If no contact is on file, open with a "
                            "brief generic greeting instead of inventing a name. Reference the "
                            "specific situation in the rep notes. End with one clear call to "
                            "action. Do not invent facts not present in the notes."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 3000,
                "reasoning": {"effort": "low"},
            },
            timeout=90,
        )
        if not response.ok:
            return (
                f"**OpenRouter error {response.status_code}**\n\n"
                f"```\n{response.text[:2000]}\n```"
            )
        message = response.json()["choices"][0]["message"]
        content = message.get("content") or message.get("reasoning") or message.get("reasoning_content")
        if not content:
            return (
                "**No email text came back.** Raw response:\n\n"
                f"```\n{response.text[:2000]}\n```"
            )
        return content

    if draft_button.value:
        email_text = draft_email(selected)
    else:
        email_text = "*Click the button above to draft an email for the selected account.*"

    mo.md(email_text)
    return


if __name__ == "__main__":
    app.run()
