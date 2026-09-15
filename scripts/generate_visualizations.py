import os
import sys 
import pandas as pd 
import matplotlib.pyplot as plt 
import seaborn as sns 
from sqlalchemy import create_engine, text 
from dotenv import load_dotenv 


# windows konsol için utf-8 desteği
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding = "utf-8")
    sys.stderr.reconfigure(encoding = "utf-8")


# ortam değişkenlerini ve veri bağlantısını kuruyoruz
load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "Trabzonspor1975.")
DB_NAME = os.getenv("DB_NAME", "ecommerce_analysis")

def get_engine():
    connection_uri = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(connection_uri)

# çıktı klasörünü hazırlıyoruz
OUTPUT_DIR = os.path.join("docs", "assets")
os.makedirs(OUTPUT_DIR, exist_ok = True)

# görselleştirme temasının ayarlarını yapıyoruz
sns.set_theme(style = "whitegrid", palette = "muted")
plt.rcParams.update({
    "font.family":"sans-serif",
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 12,
    "axes.labelweight": "semibold",
    "figure.titlesize": 16,
    "figure.titleweight": "bold"
})


# rfm segmentasyon panelini oluşturuyoruz (donut ve bar chart)

def plot_rfm_analysis(engine):
    print("RFM Segmentasyon grafiği oluşturuluyor...")

    query = """
    WITH customer_rfm_raw AS (
        SELECT
            c.customer_unique_id,
            DATEDIFF((SELECT MAX(order_purchase_timestamp) FROM orders), MAX(o.order_purchase_timestamp)) AS recency,
            COUNT(DISTINCT o.order_id) AS frequency,
            ROUND(SUM(p.payment_value), 2) AS monetary
        FROM customers c
        JOIN orders o
            ON c.customer_id = o.customer_id
        JOIN order_payments p
            ON p.order_id = o.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY c.customer_unique_id
    ),
    rfm_scores AS (
        SELECT
            customer_unique_id,
            recency,
            frequency,
            monetary,
            NTILE(5) OVER(ORDER BY recency DESC) AS r_score,
            NTILE(5) OVER(ORDER BY frequency ASC) AS f_score,
            NTILE(5) OVER(ORDER BY monetary ASC) AS m_score
        FROM customer_rfm_raw
    ),
    customer_segments AS(
        SELECT
            customer_unique_id,
            monetary,
            CASE
                WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
                WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
                WHEN r_score >= 4 AND f_score <= 2 THEN 'Potential Loyalists'
                WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
                WHEN r_score = 1 AND f_score <= 2 THEN 'Lost Customers'
                ELSE 'Regular Customers'
            END AS customer_segment
        FROM rfm_scores
    )
    SELECT
        customer_segment,
        COUNT(*) AS customer_count,
        ROUND(SUM(monetary), 2) AS total_revenue
    FROM customer_segments
    GROUP BY customer_segment
    ORDER BY total_revenue DESC
    ;
    """

    df = pd.read_sql(query, con = engine)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize= (16, 7))
    colors = sns.color_palette("Set2", len(df))

    # donut chart ile müşteri hacmi gösteriyoruz
    wedges, texts, autotexts = ax1.pie(
        df["customer_count"],
        labels = df["customer_segment"],
        autopct = "%1.1f%%",
        startangle = 140,
        colors = colors,
        wedgeprops = dict(width= 0.4, edgecolor= "white", linewidth = 2),
        pctdistance = 0.75
    )
    for autotext in autotexts:
        autotext.set_fontsize(10)
        autotext.set_weight("bold")
    ax1.set_title("Customer Volume by RFM Segment", pad = 15)
    
    # bar chart ile ciro katkısı hesaplıyoruz
    df_sorted = df.sort_values(by = "total_revenue", ascending = True)
    bars = ax2.barh(df_sorted["customer_segment"], df_sorted["total_revenue"] / 1e6, color = "#2b5c8f", edgecolor = "black", alpha = 0.85)
    ax2.set_xlabel("Total Revenue (Million R$)")
    ax2.set_title("Revenue Contribution by RFM Segment", pad = 15)


    #barların üstüne değer yazıyoruz
    for bar in bars:
        width = bar.get_width()
        ax2.text(width + 0.05, bar.get_y() + bar.get_height() / 2, f"R$ {width:.2f}M", va= "center", ha = "left", fontsize = 10, fontweight= "bold", color = "#1c3d5a")

    ax2.set_xlim(0, max(df_sorted["total_revenue"] / 1e6) * 1.2)
    plt.tight_layout()
    output_path = os.path.join(OUTPUT_DIR, "rfm_customer_segments.png")
    plt.savefig(output_path, dpi = 300, bbox_inches = "tight")
    plt.close()
    print(f" Kaydedildi: {output_path}")
    

# kohort tutulma ısı haritası yapıyoruz

def plot_cohort_retention(engine):
    print("kohort ısı haritası grafiği oluşturuluyor...")

    query = """
    WITH customer_first_purchase AS (
        SELECT
            c.customer_unique_id,
            MIN(o.order_purchase_timestamp) AS first_order_date,
            DATE_FORMAT(MIN(o.order_purchase_timestamp), '%Y-%m') AS cohort_month
        FROM customers c
        JOIN orders o
            ON c.customer_id = o.customer_id
        WHERE o.order_status = 'delivered'
        GROUP BY c.customer_unique_id
    ),
    cohort_activities AS (
        SELECT
            c.customer_unique_id,
            fp.cohort_month,
            (YEAR(o.order_purchase_timestamp) - YEAR(fp.first_order_date)) * 12 + (MONTH(o.order_purchase_timestamp) - MONTH(fp.first_order_date)) AS cohort_index
        FROM customers c
        JOIN orders o
            ON c.customer_id = o.customer_id
        JOIN customer_first_purchase fp
            ON fp.customer_unique_id = c.customer_unique_id
        WHERE o.order_status = 'delivered'
    ),
    cohort_summary AS (
        SELECT
            cohort_month,
            cohort_index,
            COUNT(DISTINCT customer_unique_id) AS active_customers
        FROM cohort_activities
        WHERE cohort_month BETWEEN '2017-01' AND '2018-03' AND cohort_index <= 6
        GROUP BY cohort_month, cohort_index
    )
    SELECT *
    FROM cohort_summary
    ORDER BY cohort_month, cohort_index
    ;
    """

    df = pd.read_sql(text(query), con = engine)


    # satırları cohort month, sütunları cohort index olarak ayarlıyoruz
    cohort_pivot = df.pivot(index = "cohort_month", columns= "cohort_index", values= "active_customers")
    cohort_size = cohort_pivot.iloc[:, 0]
    retention_matrix = cohort_pivot.divide(cohort_size, axis = 0) * 100

    # index 0 yerine sonraki ayları daha net göstermek için sadece m1-m6'yı görselleştiriyoruz
    retention_m1_m6 = retention_matrix.drop(columns =[0])

    plt.figure(figsize = (12,8))
    sns.heatmap(
        retention_m1_m6,
        annot = True,
        fmt = ".2f",
        cmap = "YlGnBu",
        cbar_kws = {"label": "Retention Rate (%)"},
        linewidths = 0.5,
        linecolor = "white",
        vmin = 0,
        vmax = 1.0 # eticaret tekrar satın alma oranlarına uygun ölçek
    )


    # y ekseni etiketlerine cohort boyutu ekliyoruz
    y_labels = [f"{month} (n={int(size):,})" for month, size in zip(cohort_pivot.index, cohort_size)]
    plt.yticks(ticks = [i + 0.5 for i in range(len(y_labels))], labels = y_labels, rotation = 0)
    plt.xticks(ticks= [i + 0.5 for i in range(retention_m1_m6.shape[1])], labels = [f"Month +{i}" for i in retention_m1_m6.columns])

    plt.title("Olist Customer Cohort Retention Rate (%) [M1 - M6]", pad = 15)
    plt.xlabel("Months Since First Purchase")
    plt.ylabel("Cohort Month (Initial Acquisition)")

    output_path = os.path.join(OUTPUT_DIR, "cohort_retention_heatmap.png")
    plt.savefig(output_path, dpi= 300, bbox_inches = "tight")
    plt.close()
    print(f"kaydedildi: {output_path}")



# pareto (%80/%20) analiz grafiği oluşturuyoruz

def plot_category_pareto(engine):
    print(" kategori pareto oluşturuluyor")

    query = """
    WITH category_revenue AS (
        SELECT
            pr.category_name,
            ROUND(SUM(oi.price), 2) AS total_revenue
        FROM vw_cleaned_products pr
        JOIN order_items oi
            ON  pr.product_id = oi.product_id
        JOIN orders o
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY pr.category_name
    )
    SELECT
        category_name,
        total_revenue,
        ROUND(SUM(total_revenue) OVER(ORDER BY total_revenue DESC) * 100 / SUM(total_revenue) OVER(), 2) AS cumulative_pct
    FROM category_revenue
    ORDER BY total_revenue DESC
    LIMIT 20
    ;
    """

    df = pd.read_sql(text(query), con = engine)


    # kategori isimlerini okunabilir formata getiriyoruz
    df["display_name"] = df["category_name"].str.replace("_"," ").str.title()

    fig, ax1 = plt.subplots(figsize=(15,7))
    ax2 = ax1.twinx()

    # bar chart ile kategori cirosu hesaplıyoruz

    bars = ax1.bar(df["display_name"], df["total_revenue"] / 1e3, color= "#3498db", alpha = 0.85, edgecolor= "black", label = "Revenue (k R$)")
    ax1.set_ylabel("Revenue (Thousand R$)", color = "#2c3e50", fontweight = "bold")
    ax1.tick_params(axis = "y", labelcolor = "#2c3e50")
    ax1.set_xticks(range(len(df)))
    ax1.set_xticklabels(df["display_name"], rotation = 45, ha= "right")


    # line plot ile kümülatif yüzde gösteriyoruz
    ax2.plot(df["display_name"], df["cumulative_pct"], color = "#e74c3c", marker = "o", linewidth = 2.5, label = "Cumulative %")
    ax2.set_ylabel("Cumulative Revenue Share (%)", color = "#c0392b", fontweight = "bold")
    ax2.tick_params(axis = "y", labelcolor = "#c0392b")
    ax2.set_ylim(0, 105)


    # %80 referans çizgisi

    ax2.axhline(80, color = "gray", linestyle = "--", linewidth = 1.5, alpha = 0.7)
    ax2.text(len(df) - 3, 82, "80% Pareto Threshold", color = "#555555", fontweight = "bold", fontsize = 10)

    plt.title("Top 20 Categories Revenue & Pareto Cumulative Share (80/20 Rule)", pad = 15)
    plt.grid(False)
    plt.tight_layout()

    output_path = os.path.join(OUTPUT_DIR, "category_pareto_curve.png")
    plt.savefig(output_path, dpi = 300, bbox_inches = "tight")
    plt.close()
    print(f"kaydedildi: {output_path}")


# aylık ciro ve mom büyüme trendi


def plot_monthly_sales_trend(engine):
    print("aylık ciro ve büyüme trend grafiği oluşturuluyor...")


    query = """
    WITH monthly_sales AS (
        SELECT
            SUBSTRING(o.order_purchase_timestamp, 1, 7) AS month_period,
            ROUND(SUM(p.payment_value), 2) AS monthly_revenue
        FROM orders o
        JOIN order_payments p
            ON o.order_id = p.order_id
        WHERE o.order_status = 'delivered' AND o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-09-01'
        GROUP BY month_period
    ),
    monthly_with_lag AS (
        SELECT
            month_period,
            monthly_revenue,
            LAG(monthly_revenue, 1) OVER(ORDER BY month_period) AS prev_month_revenue
        FROM monthly_sales
    )
    SELECT
        month_period,
        monthly_revenue,
        ROUND((monthly_revenue - prev_month_revenue) * 100 / prev_month_revenue, 2) AS mom_growth_pct
    FROM monthly_with_lag
    ORDER BY month_period
    ;
    """

    df = pd.read_sql(text(query), con = engine)

    fig, ax1 = plt.subplots(figsize = (14, 6))
    ax2 = ax1.twinx()


    # ciro çubukları oluşturuyoruz
    bars = ax1.bar(df["month_period"], df["monthly_revenue"] / 1e6, color = "#2ecc71", alpha = 0.75, edgecolor = "black", label = "Monthly Revenue (M R$)")
    ax1.set_ylabel("Monthly Revenue (Million R$)", color = "#27ae60", fontweight = "bold")
    ax1.tick_params(axis = "y", labelcolor = "#27ae60")
    ax1.set_xticks(range(len(df)))
    ax1.set_xticklabels(df["month_period"], rotation = 45, ha = "right")


    # MoM büyüme çizgisi oluşturuyoruz
    ax2.plot(df["month_period"], df["mom_growth_pct"], color = "#8e44ad", marker = "s", linewidth= 2.5, label = "MoM Growth %")
    ax2.set_ylabel("MoM Growth Rate (%)", color = "#8e44ad", fontweight = "bold")
    ax2.tick_params(axis ="y", labelcolor = "#8e44ad")
    ax2.axhline(0, color ="black", linestyle = ":", linewidth =1, alpha = 0.6)

    plt.title("Olist Monthly Revenue Trend & Month-over-Month (MoM) Growth (%)", pad = 15)
    plt.grid(False)
    plt.tight_layout()

    output_path = os.path.join(OUTPUT_DIR, "monthly_sales_trend.png")
    plt.savefig(output_path, dpi = 300, bbox_inches = "tight")
    plt.close()
    print(f"kaydedildi: {output_path}")


#ana çalıştırıcıyı oluşturuyoruz

def main():
    print("=" * 60)
    print("ecommerce analytics visualization generator başlatılıyor")
    print("=" * 60)

    try:
        engine = get_engine()
        plot_rfm_analysis(engine)
        plot_cohort_retention(engine)
        plot_category_pareto(engine)
        plot_monthly_sales_trend(engine)
        print(" tüm grafikler başarıyla 'docs/assets' klasörüne kaydedildi")
    except Exception as e:
        print(f"\n bir hata oluştu: {e}")

if __name__ == "__main__":
    main()