import streamlit as st
import pandas as pd
import plotly.express as px

# -----------------------------------------------------------------------------
# KONFIGURACJA KOLUMN (Dostosuj to do swojego pliku Excel!)
# -----------------------------------------------------------------------------
# Wpisz tutaj dokładne nazwy kolumn z pierwszego wiersza Twojego Excela
COL_DATA = 'Data'           # Kolumna z datą (np. 'Data', 'Termin')
COL_TYDZIEN = 'Tydzień'     # Kolumna z numerem tygodnia
COL_MIESIAC = 'Miesiąc'     # Kolumna z nazwą miesiąca
COL_ROK = 'Rok'             # Kolumna z rokiem
COL_ILOSC = 'Sztuki'        # Kolumna z liczbą sztuk (np. 'Ilość', 'Szt')
COL_M2 = 'm2'               # Kolumna z metrami kwadratowymi
COL_TYP = 'Typ ściany'      # Kolumna z typem ściany
COL_PROJEKT = 'Projekt'     # Kolumna z nazwą projektu/nr kontenera

# -----------------------------------------------------------------------------
# KONFIGURACJA STRONY
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Dashboard Produkcji - Power BI Clone", layout="wide")

st.title("📊 Interaktywny Dashboard Produkcji")
st.markdown("Wgraj plik Excel, aby wygenerować raport.")

# -----------------------------------------------------------------------------
# ŁADOWANIE DANYCH
# -----------------------------------------------------------------------------
uploaded_file = st.file_uploader("Wybierz plik Excel", type=["xlsx", "xls"])

@st.cache_data
def load_data(file):
    try:
        df = pd.read_excel(file)
        # Opcjonalnie: Konwersja daty na datetime, jeśli jeszcze nie jest
        if COL_DATA in df.columns:
            df[COL_DATA] = pd.to_datetime(df[COL_DATA])
        return df
    except Exception as e:
        st.error(f"Błąd podczas wczytywania pliku: {e}")
        return None

if uploaded_file is not None:
    df = load_data(uploaded_file)
    
    if df is not None:
        # ---------------------------------------------------------------------
        # SIDEBAR - FILTRY
        # ---------------------------------------------------------------------
        st.sidebar.header("Filtry")

        # 1. Filtr Roku
        dostepne_lata = sorted(df[COL_ROK].unique()) if COL_ROK in df.columns else []
        wybrane_lata = st.sidebar.multiselect("Wybierz Rok", dostepne_lata, default=dostepne_lata)

        # 2. Filtr Miesiąca
        dostepne_miesiace = sorted(df[COL_MIESIAC].unique().astype(str)) if COL_MIESIAC in df.columns else []
        wybrane_miesiace = st.sidebar.multiselect("Wybierz Miesiąc", dostepne_miesiace, default=dostepne_miesiace)

        # 3. Filtr Tygodnia
        dostepne_tygodnie = sorted(df[COL_TYDZIEN].unique()) if COL_TYDZIEN in df.columns else []
        # Domyślnie zaznaczamy wszystkie, ale użytkownik może odznaczyć
        wybrane_tygodnie = st.sidebar.multiselect("Wybierz Tydzień", dostepne_tygodnie, default=dostepne_tygodnie)
        
        # 4. Filtr Projektu
        dostepne_projekty = sorted(df[COL_PROJEKT].unique().astype(str)) if COL_PROJEKT in df.columns else []
        wybrane_projekty = st.sidebar.multiselect("Wybierz Projekt", dostepne_projekty, default=dostepne_projekty)

        # LOGIKA FILTROWANIA
        maska = pd.Series([True] * len(df))
        
        if wybrane_lata:
            maska &= df[COL_ROK].isin(wybrane_lata)
        if wybrane_miesiace:
            maska &= df[COL_MIESIAC].isin(wybrane_miesiace)
        if wybrane_tygodnie:
            maska &= df[COL_TYDZIEN].isin(wybrane_tygodnie)
        if wybrane_projekty:
            maska &= df[COL_PROJEKT].isin(wybrane_projekty)

        df_filtered = df[maska]

        # ---------------------------------------------------------------------
        # KPI (Duże liczby na górze)
        # ---------------------------------------------------------------------
        kpi1, kpi2, kpi3 = st.columns(3)
        total_szt = df_filtered[COL_ILOSC].sum() if COL_ILOSC in df_filtered.columns else 0
        total_m2 = df_filtered[COL_M2].sum() if COL_M2 in df_filtered.columns else 0
        ilosc_proj = df_filtered[COL_PROJEKT].nunique() if COL_PROJEKT in df_filtered.columns else 0

        kpi1.metric("Suma Sztuk", f"{total_szt:,.0f}")
        kpi2.metric("Suma m2", f"{total_m2:,.2f} m²")
        kpi3.metric("Aktywne Projekty", ilosc_proj)

        st.divider()

        # ---------------------------------------------------------------------
        # WYKRESY - RZĄD 1 (Słupkowe wg Czasu)
        # ---------------------------------------------------------------------
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Ściany (szt) wg Tygodnia")
            if COL_TYDZIEN in df_filtered.columns and COL_ILOSC in df_filtered.columns:
                # Agregacja danych
                chart_data = df_filtered.groupby(COL_TYDZIEN)[COL_ILOSC].sum().reset_index()
                fig_bar_szt = px.bar(chart_data, x=COL_TYDZIEN, y=COL_ILOSC, text_auto=True,
                                     color_discrete_sequence=['#2E86C1'])
                fig_bar_szt.update_layout(xaxis_title="Tydzień", yaxis_title="Sztuki")
                st.plotly_chart(fig_bar_szt, use_container_width=True)

        with col2:
            st.subheader("Ściany (m2) wg Tygodnia")
            if COL_TYDZIEN in df_filtered.columns and COL_M2 in df_filtered.columns:
                # Agregacja danych
                chart_data_m2 = df_filtered.groupby(COL_TYDZIEN)[COL_M2].sum().reset_index()
                fig_bar_m2 = px.bar(chart_data_m2, x=COL_TYDZIEN, y=COL_M2, text_auto='.0f',
                                    color_discrete_sequence=['#2E86C1'])
                fig_bar_m2.update_layout(xaxis_title="Tydzień", yaxis_title="Metry kwadratowe")
                st.plotly_chart(fig_bar_m2, use_container_width=True)

        # ---------------------------------------------------------------------
        # WYKRESY - RZĄD 2 (Treemap i Kołowy)
        # ---------------------------------------------------------------------
        col3, col4 = st.columns([2, 1]) # Treemap szerszy, Pie węższy

        with col3:
            st.subheader("Suma elementów wg Projektu (Treemap)")
            if COL_PROJEKT in df_filtered.columns and COL_ILOSC in df_filtered.columns:
                fig_tree = px.treemap(df_filtered, path=[COL_PROJEKT], values=COL_ILOSC,
                                      color=COL_PROJEKT, 
                                      hover_data=[COL_M2])
                fig_tree.update_layout(margin=dict(t=10, l=10, r=10, b=10))
                st.plotly_chart(fig_tree, use_container_width=True)

        with col4:
            st.subheader("m2 wg Typu Ścian")
            if COL_TYP in df_filtered.columns and COL_M2 in df_filtered.columns:
                fig_pie = px.pie(df_filtered, values=COL_M2, names=COL_TYP, 
                                 hole=0.4) # Donut chart jak w wideo
                fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                fig_pie.update_layout(showlegend=False, margin=dict(t=20, l=20, r=20, b=20))
                st.plotly_chart(fig_pie, use_container_width=True)

        # ---------------------------------------------------------------------
        # TABELA DANYCH
        # ---------------------------------------------------------------------
        st.subheader("Podgląd danych")
        st.dataframe(df_filtered, use_container_width=True)

else:
    st.info("Czekam na plik Excel...")