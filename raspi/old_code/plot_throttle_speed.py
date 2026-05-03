#!/usr/bin/env python3
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import argparse

def simple_low_pass_filter(data, window_size=3):
    """
    Apply a simple low-pass filter by averaging the last N values
    """
    filtered_data = np.zeros_like(data)
    for i in range(len(data)):
        # For each point, take the average of up to window_size previous points
        start_idx = max(0, i - window_size + 1)
        filtered_data[i] = np.mean(data[start_idx:i+1])
    return filtered_data

def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Plot throttle and speed data with optional filtering')
    parser.add_argument('-n', '--filter-window', type=int, default=3, 
                        help='Window size for low-pass filter (default: 3)')
    args = parser.parse_args()
    
    # CSVファイルを読み込む（ヘッダーなし）
    df = pd.read_csv('throttle-speed.csv', header=None, names=['throttle', 'speed'])

    # RPSに変換
    df['speed'] = abs(df['speed']*1.5)

    df['throttle'] = abs(df['throttle'])
    
    # 速度データにローパスフィルタを適用
    df['filtered_speed'] = simple_low_pass_filter(df['speed'].values, args.filter_window)

    # 時間軸を作成（インデックスを時間として使用）
    time = np.arange(len(df))

    # プロットの設定
    fig, ax1 = plt.subplots(figsize=(10, 6))

    # 1列目のデータ用の軸を設定
    color1 = 'tab:blue'
    ax1.set_xlabel('Time')
    ax1.set_ylabel('Throttle', color=color1)
    ax1.plot(time, df['throttle'], color=color1, label='Throttle')
    ax1.tick_params(axis='y', labelcolor=color1)

    # 1列目のデータの最小値と最大値に合わせて軸の範囲を設定
    throttle_min = df['throttle'].min()
    throttle_max = df['throttle'].max()
    throttle_margin = (throttle_max - throttle_min) * 0.1  # 10%のマージンを追加
    ax1.set_ylim(throttle_min - throttle_margin, throttle_max + throttle_margin)

    # 2列目のデータ用の軸を作成
    ax2 = ax1.twinx()
    color2 = 'tab:gray'
    color3 = 'tab:orange'  # フィルタリングされたデータ用の色
    ax2.set_ylabel('RPS', color=color2)
    ax2.plot(time, df['speed'], color=color2, label='Speed')
    ax2.plot(time, df['filtered_speed'], color=color3, linestyle='--', 
             label=f'Filtered Speed (n={args.filter_window})')
    ax2.tick_params(axis='y', labelcolor=color2)

    # 2列目のデータの最小値と最大値に合わせて軸の範囲を設定
    speed_min = min(df['speed'].min(), df['filtered_speed'].min())
    speed_max = max(df['speed'].max(), df['filtered_speed'].max())
    speed_margin = (speed_max - speed_min) * 0.1  # 10%のマージンを追加
    ax2.set_ylim(speed_min - speed_margin, speed_max + speed_margin)

    # グリッドを追加
    ax1.grid(True, linestyle='--', alpha=0.7)

    # タイトルを設定
    plt.title('Throttle and Speed over Time')

    # 凡例を追加
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

    # レイアウトを調整
    fig.tight_layout()

    # グラフを保存
    plt.savefig('throttle_speed_plot.png', dpi=300, bbox_inches='tight')

    # グラフを表示
    plt.show()

if __name__ == "__main__":
    main()
