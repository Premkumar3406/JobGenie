import streamlit as st


def render_table(headers, rows, column_widths=None):
    widths = column_widths or [1] * len(headers)
    header_columns = st.columns(widths)
    for column, header in zip(header_columns, headers):
        column.markdown(f"**{header}**")

    st.divider()
    for row in rows:
        columns = st.columns(widths)
        for column, value in zip(columns, row):
            column.write(value or "—")
        st.divider()
