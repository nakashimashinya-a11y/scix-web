#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「売上ラボ」（/column-bess-earnings・英 Revenue Lab・中 收益实验室）へのリンクの字（2026-12-27 中島「売上ラボにする」）。

検索の題（<title>）には、探される言葉（売上シミュレーション・revenue simulator・收益模拟）を残してある。
題を写してリンクの字にする台本（build_guides・build_reading_guides・build_newsroom）は、ここを通して、見せる字から前の言い方を外す。"""
NAME = {"ja": "売上ラボ", "en": "Revenue Lab", "zh": "收益实验室"}      # 見せる名前の元。頁を焼く台本（scripts/sim_earn.py）はここを読む
LINK = {
    "売上ラボ｜蓄電所の売上シミュレーション（2MWは、どこで、いくら稼げるか）": "売上ラボ｜2MWの蓄電所は、どこで、いくら稼げるか",
    "Revenue Lab: BESS revenue simulator for Japan (2MW, by area)": "Revenue Lab: what a 2MW battery plant earns in Japan, by area",
    "收益实验室｜储能电站收益模拟（2MW在日本能赚多少）": "收益实验室｜2MW储能电站在日本能赚多少",
}


def link_name(title: str) -> str:
    return LINK.get(title, title)
