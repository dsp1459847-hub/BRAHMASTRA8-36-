import streamlit as st
import pandas as pd
import numpy as np
from datetime import timedelta
from collections import Counter

st.set_page_config(page_title="MAYA AI - Power Investment Engine", layout="wide")

st.title("MAYA AI 🧩: 3-Part Power Investment Engine")
st.markdown("Yeh system Final Numbers ko unki **Takat (Strength)** ke hisaab se 3 hisson mein baant-ta hai aur unka **Win Percentage (%)** nikalta hai, taaki aap apna paisa sahi jagah invest kar sakein.")

# --- 1. Sidebar ---
st.sidebar.header("📁 Data Settings")
uploaded_file = st.sidebar.file_uploader("Upload CSV/Excel", type=['csv', 'xlsx'])
shift_names = ["DS", "FD", "GD", "GL", "DB", "SG", "ZA"]
target_shift_name = st.sidebar.selectbox("🎯 Target Shift", shift_names)
selected_end_date = st.sidebar.date_input("Calculation Date")
max_limit = st.sidebar.slider("Elimination Limit", 2, 5, 4)

if uploaded_file is not None:
    try:
        # --- 2. Data Cleaning ---
        if uploaded_file.name.endswith('.csv'): df = pd.read_csv(uploaded_file)
        else: df = pd.read_excel(uploaded_file)
        
        df['DATE'] = pd.to_datetime(df['DATE'], errors='coerce')
        df = df.sort_values(by='DATE').reset_index(drop=True)
        for col in shift_names:
            if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

        filtered_df = df[df['DATE'].dt.date <= selected_end_date].copy()
        if len(filtered_df) == 0: st.stop()
        
        target_date_next = filtered_df['DATE'].iloc[-1] + timedelta(days=1)

        # --- 3. LOGIC FUNCTIONS ---
        def get_sub_parts_and_elim(past_list, limit):
            past_list = [int(x) for x in past_list if pd.notna(x)]
            
            # Scores for Ranking
            scores = {n: 0 for n in range(100)}
            eliminated = set()
            
            for days in range(1, 31):
                if len(past_list) < days: continue
                sheet = past_list[-days:]
                counts = Counter(sheet)
                if len(counts) == len(sheet) and len(sheet) > 1: eliminated.update(sheet)
                for num, freq in counts.items():
                    if freq >= limit: eliminated.add(num)
                    scores[num] += freq
            
            ranked_nums = sorted(range(100), key=lambda x: scores[x], reverse=True)
            
            high = ranked_nums[0:33]
            medium = ranked_nums[33:66]
            low = ranked_nums[66:100]
            
            sub_parts = {
                "H1": high[0:11],   "H2": high[11:22],  "H3": high[22:33],
                "M1": medium[0:11], "M2": medium[11:22], "M3": medium[22:33],
                "L1": low[0:11],    "L2": low[11:22],   "L3": low[22:34]
            }
            
            return sub_parts, list(eliminated), scores

        def get_part_name(num, sub_parts_dict):
            for part_name, num_list in sub_parts_dict.items():
                if num in num_list: return part_name
            return None

        def chunk_3(lst):
            if not lst: return [], [], []
            k, m = divmod(len(lst), 3)
            return [lst[i * k + min(i, m):(i + 1) * k + min(i + 1, m)] for i in range(3)]

        # --- 4. HISTORY BACKTESTING ---
        valid_dates = filtered_df.dropna(subset=[target_shift_name])['DATE'].tolist()
        test_dates = valid_dates[-30:] if len(valid_dates) > 30 else valid_dates
        
        hit_history = {
            "High": {"H1": 0, "H2": 0, "H3": 0},
            "Medium": {"M1": 0, "M2": 0, "M3": 0},
            "Low": {"L1": 0, "L2": 0, "L3": 0}
        }
        
        with st.spinner("🔍 Takatvar Hisson ki Calculation ho rahi hai..."):
            for t_date in test_dates:
                past_df = filtered_df[filtered_df['DATE'] < t_date]
                if len(past_df) < 15: continue
                
                past_nums = past_df[target_shift_name].tolist()
                actual_val = filtered_df[filtered_df['DATE'] == t_date][target_shift_name].values[0]
                
                if pd.notna(actual_val):
                    actual_num = int(actual_val)
                    sub_parts_past, _, _ = get_sub_parts_and_elim(past_nums, max_limit)
                    winning_part = get_part_name(actual_num, sub_parts_past)
                    
                    if winning_part:
                        if "H" in winning_part: hit_history["High"][winning_part] += 1
                        elif "M" in winning_part: hit_history["Medium"][winning_part] += 1
                        elif "L" in winning_part: hit_history["Low"][winning_part] += 1

        best_H = max(hit_history["High"], key=hit_history["High"].get)
        best_M = max(hit_history["Medium"], key=hit_history["Medium"].get)
        best_L = max(hit_history["Low"], key=hit_history["Low"].get)

        # --- 5. LIVE CALCULATION FOR TODAY ---
        past_for_today = filtered_df[target_shift_name].tolist()
        today_sub_parts, elim_today, today_scores = get_sub_parts_and_elim(past_for_today, max_limit)
        
        # 1. Get Base 33 Numbers
        initial_33_numbers = today_sub_parts[best_H] + today_sub_parts[best_M] + today_sub_parts[best_L]
        
        # 2. Find Jackpot (Red) Numbers (Which are in initial_33 AND eliminated)
        jackpot_numbers = [n for n in initial_33_numbers if n in elim_today]
        
        # 3. RANKING THE FINAL 33 NUMBERS (Money Management Logic)
        # Inko unke pichle 30 din ke score ke hisaab se rank karte hain
        ranked_final_list = sorted(initial_33_numbers, key=lambda x: today_scores[x], reverse=True)
        
        # Divide into 3 Parts
        part_1, part_2, part_3 = chunk_3(ranked_final_list)
        
        # Calculate Power Percentages
        score_p1 = sum([today_scores[n] for n in part_1])
        score_p2 = sum([today_scores[n] for n in part_2])
        score_p3 = sum([today_scores[n] for n in part_3])
        total_score = score_p1 + score_p2 + score_p3
        
        pct_p1 = (score_p1 / total_score * 100) if total_score > 0 else 33.33
        pct_p2 = (score_p2 / total_score * 100) if total_score > 0 else 33.33
        pct_p3 = (score_p3 / total_score * 100) if total_score > 0 else 33.33

        # HTML Formatter for display
        def render_html_numbers(num_list):
            num_list.sort()
            html_str = "<div style='font-size: 20px; line-height: 2; word-spacing: 12px;'>"
            for n in num_list:
                n_str = f"{n:02d}"
                if n in jackpot_numbers:
                    # LAL RANG BOLD for Jackpot Trap Numbers
                    html_str += f"<span style='color: #FF4B4B; border: 2px solid #FF4B4B; padding: 4px; border-radius: 5px; font-weight: bold;'>{n_str}</span> "
                else:
                    html_str += f"<span style='color: white;'>{n_str}</span> "
            html_str += "</div>"
            return html_str

        # --- 6. DISPLAY RESULTS ---
        st.markdown("---")
        st.header(f"💰 Power Investment Breakdown ({target_date_next.strftime('%d %B %Y')})")
        st.write("Niche final numbers ko unki andar ki takat ke hisaab se 3 hisson mein baanta gaya hai. **LAL (RED)** color wale numbers 'Jackpot Trap' hain (Khatarnak par profitable).")

        c1, c2, c3 = st.columns(3)
        
        with c1:
            st.success(f"### 🏆 PART 1 (Top Power)\n**Win Chance: {pct_p1:.1f}%**")
            st.write("*(Sabse majboot numbers. Yahan heavy risk liya ja sakta hai)*")
            st.markdown(render_html_numbers(part_1), unsafe_allow_html=True)
            
        with c2:
            st.warning(f"### ⚡ PART 2 (Mid Power)\n**Win Chance: {pct_p2:.1f}%**")
            st.write("*(Average majboot. Yahan backup balance rakhna chahiye)*")
            st.markdown(render_html_numbers(part_2), unsafe_allow_html=True)
            
        with c3:
            st.info(f"### ❄️ PART 3 (Low Power)\n**Win Chance: {pct_p3:.1f}%**")
            st.write("*(Normal numbers. Yahan sirf investment recover karne ka risk lein)*")
            st.markdown(render_html_numbers(part_3), unsafe_allow_html=True)

        st.markdown("---")
        if jackpot_numbers:
            st.error(f"### 🚨 JACKPOT ALERT ({len(jackpot_numbers)} Numbers)")
            st.write("Dhyan Dein: Upar diye gaye **LAL (RED)** numbers par nazar rakhein. Yeh operators ke trap numbers hain!")
            st.write(", ".join([f"{n:02d}" for n in sorted(jackpot_numbers)]))

    except Exception as e:
        st.error(f"Error processing data: {e}")
else:
    st.info("👈 Data upload karein aur Target Shift select karein.")
          
