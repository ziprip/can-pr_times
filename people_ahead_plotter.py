#!/usr/bin/env python3
"""
People Ahead Analysis Plotter
============================

This script reads the IRCC processing times CSV data and creates visualizations showing:
1. Number of people ahead over time
2. Delta (change) in people ahead between months

Author: AI Assistant
Date: 2025-09-12
Usage: python people_ahead_plotter.py
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from pathlib import Path

def load_and_process_data(csv_file):
    """Load CSV data and process it for visualization."""
    try:
        # Read the CSV file
        df = pd.read_csv(csv_file)
        
        # Convert Date column to datetime
        df['Date'] = pd.to_datetime(df['Date'], format='%B %Y')
        
        # Sort by date to ensure proper ordering
        df = df.sort_values('Date').reset_index(drop=True)
        
        # Calculate delta (change) in people ahead
        df['People_Ahead_Delta'] = df['People_Ahead'].diff()
        
        print(f"✅ Loaded {len(df)} records from CSV")
        print(f"📅 Date range: {df['Date'].min().strftime('%B %Y')} to {df['Date'].max().strftime('%B %Y')}")
        print(f"👥 People ahead range: {df['People_Ahead'].min():,} to {df['People_Ahead'].max():,}")
        
        return df
        
    except Exception as e:
        print(f"❌ Error loading CSV file: {e}")
        return None

def create_people_ahead_plots(df, output_file="people_ahead_analysis.png"):
    """Create dual plots showing people ahead and delta changes."""
    try:
        # Create figure with two subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
        
        # Plot 1: People Ahead Over Time
        ax1.plot(df['Date'], df['People_Ahead'], 
                marker='o', linewidth=3, markersize=8, 
                color='#E74C3C', markerfacecolor='#C0392B', 
                markeredgecolor='white', markeredgewidth=2)
        
        ax1.set_title('IRCC Processing Times: People Ahead in Queue Over Time\n(August 2023 - August 2025)', 
                     fontsize=16, fontweight='bold', pad=20)
        ax1.set_xlabel('Application Month', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Number of People Ahead', fontsize=12, fontweight='bold')
        
        # Format y-axis to show numbers in thousands
        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1000:.0f}K'))
        
        # Add value labels on points
        for i, (date, people) in enumerate(zip(df['Date'], df['People_Ahead'])):
            ax1.annotate(f'{people/1000:.1f}K', 
                        (date, people), 
                        textcoords="offset points", 
                        xytext=(0,10), 
                        ha='center', 
                        fontsize=9, 
                        fontweight='bold',
                        bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7))
        
        # Add grid
        ax1.grid(True, alpha=0.3, linestyle='--')
        
        # Plot 2: Delta (Change) in People Ahead
        colors = ['green' if x >= 0 else 'red' for x in df['People_Ahead_Delta'].fillna(0)]
        bars = ax2.bar(df['Date'], df['People_Ahead_Delta'].fillna(0), 
                      color=colors, alpha=0.7, width=20)
        
        ax2.set_title('Monthly Change in People Ahead (Delta)', 
                     fontsize=14, fontweight='bold', pad=15)
        ax2.set_xlabel('Application Month', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Change in People Ahead', fontsize=12, fontweight='bold')
        
        # Format y-axis to show numbers in thousands
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1000:.0f}K'))
        
        # Add value labels on bars
        for bar, delta in zip(bars, df['People_Ahead_Delta'].fillna(0)):
            if not pd.isna(delta) and delta != 0:
                height = bar.get_height()
                ax2.annotate(f'{delta/1000:+.1f}K',
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3 if height >= 0 else -15),
                            textcoords="offset points",
                            ha='center', va='bottom' if height >= 0 else 'top',
                            fontsize=9, fontweight='bold')
        
        # Add horizontal line at y=0
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=1, alpha=0.5)
        
        # Add grid
        ax2.grid(True, alpha=0.3, linestyle='--')
        
        # Format x-axis for both plots
        for ax in [ax1, ax2]:
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # Adjust layout
        plt.tight_layout()
        
        # Save the plot
        output_path = Path(output_file)
        plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                   facecolor='white', edgecolor='none')
        
        print(f"✅ People ahead analysis plot saved to: {output_path}")
        
        # Close the plot
        plt.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating plots: {e}")
        return False

def generate_summary_stats(df, output_file="people_ahead_summary.txt"):
    """Generate summary statistics for the people ahead analysis."""
    try:
        with open(output_file, 'w') as f:
            f.write("IRCC Processing Times: People Ahead Analysis\n")
            f.write("=" * 50 + "\n")
            f.write(f"Analysis Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Data Period: {df['Date'].min().strftime('%B %Y')} - {df['Date'].max().strftime('%B %Y')}\n\n")
            
            f.write("Monthly Breakdown:\n")
            f.write("-" * 40 + "\n")
            for _, row in df.iterrows():
                delta_str = ""
                if pd.notna(row['People_Ahead_Delta']):
                    delta_str = f" ({row['People_Ahead_Delta']:+,.0f})"
                f.write(f"{row['Date'].strftime('%B %Y'):>15}: {row['People_Ahead']:>7,} people{delta_str}\n")
            
            f.write(f"\nSummary Statistics:\n")
            f.write("-" * 30 + "\n")
            f.write(f"Average people ahead: {df['People_Ahead'].mean():,.0f}\n")
            f.write(f"Minimum people ahead: {df['People_Ahead'].min():,}\n")
            f.write(f"Maximum people ahead: {df['People_Ahead'].max():,}\n")
            f.write(f"Total increase: {df['People_Ahead'].iloc[-1] - df['People_Ahead'].iloc[0]:,} people\n")
            f.write(f"Average monthly increase: {df['People_Ahead_Delta'].mean():,.0f} people\n")
            f.write(f"Largest monthly increase: {df['People_Ahead_Delta'].max():,.0f} people\n")
            f.write(f"Total records analyzed: {len(df)}\n")
        
        print(f"✅ People ahead summary saved to: {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error generating summary: {e}")
        return False

def main():
    """Main function to run the people ahead analysis."""
    print("📊 IRCC People Ahead Analysis - Plotter")
    print("=" * 50)
    
    # Define file paths
    csv_file = "ircc_processing_times_data.csv"
    plot_file = "people_ahead_analysis.png"
    summary_file = "people_ahead_analysis_summary.txt"
    
    # Check if CSV file exists
    if not Path(csv_file).exists():
        print(f"❌ CSV file not found: {csv_file}")
        print("Please make sure the IRCC processing times CSV file is in the current directory.")
        return False
    
    # Load and process data
    df = load_and_process_data(csv_file)
    if df is None:
        return False
    
    # Create the plots
    if not create_people_ahead_plots(df, plot_file):
        return False
    
    # Generate summary statistics
    if not generate_summary_stats(df, summary_file):
        return False
    
    print(f"\n🎉 Analysis completed successfully!")
    print(f"📁 Generated files:")
    print(f"   📈 Plot: {plot_file}")
    print(f"   📝 Summary: {summary_file}")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        print("\n❌ Analysis failed!")
        exit(1)
    else:
        print("\n✅ All processing completed successfully!")
        exit(0)