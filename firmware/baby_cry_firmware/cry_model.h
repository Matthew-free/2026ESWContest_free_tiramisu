// 아기 울음 판별기 (기기 안에서 실행) — 팀 티라미수
// 1) cm_push_frame(): 512샘플(32ms)마다 호출 → 24개 멜 밴드 log 에너지를 링버퍼에 저장
// 2) cm_cry_prob():   최근 62프레임(약 2초)로 특징 84개를 만들고 신경망 3개(앙상블) 평균으로 울음 확률(0~1) 계산
// v3: 기존 50개 + 밴드별 시간 변화 24개 + 음색·음높이(평탄도, 주 주파수, 피크 세기, 고역 비율) 10개
// 파이썬 학습 코드(ml/feat.py)와 같은 계산을 하도록 맞춰 두었고, PC에서 결과가 같은지 검증함(ml/test_host.c).
#pragma once
#include <math.h>
#include <stdint.h>
#include "cry_model_weights.h"

static float cm_ring[CM_NF][CM_NB];
static float cm_sx[CM_NF][4];   // 프레임별 평탄도 · 주 주파수(bin) · 피크 세기 · 고역 비율
static int   cm_pos = 0, cm_count = 0;
static float cm_re[CM_N], cm_im[CM_N];

// 제자리 radix-2 FFT (N=512)
static void cm_fft(float* re, float* im, int n) {
  for (int i = 1, j = 0; i < n; i++) {
    int bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { float t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
  }
  for (int len = 2; len <= n; len <<= 1) {
    float ang = -2.0f * (float)M_PI / len;
    float wr = cosf(ang), wi = sinf(ang);
    for (int i = 0; i < n; i += len) {
      float cr = 1.0f, ci = 0.0f;
      for (int k = 0; k < len / 2; k++) {
        int a = i + k, b = i + k + len / 2;
        float xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi;
        re[a] += xr;        im[a] += xi;
        float t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
}

static inline void cm_push_frame(const int16_t* buf) {
  for (int i = 0; i < CM_N; i++) {
    float w = 0.54f - 0.46f * cosf(2.0f * (float)M_PI * i / (CM_N - 1));
    cm_re[i] = (float)buf[i] * w; cm_im[i] = 0.0f;
  }
  cm_fft(cm_re, cm_im, CM_N);
  for (int b = 0; b < CM_NB; b++) {
    int l = CM_MEL_BINS[b], c = CM_MEL_BINS[b + 1], r = CM_MEL_BINS[b + 2];
    float e = 0.0f;
    for (int k = l; k < c; k++) e += (float)(k - l) / (float)(c - l > 0 ? c - l : 1) * (cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k]);
    for (int k = c; k < r; k++) e += (float)(r - k) / (float)(r - c > 0 ? r - c : 1) * (cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k]);
    cm_ring[cm_pos][b] = logf(e + 1e-3f);
  }
  {  // 음색 · 음높이 특징 (ml/feat.py frame_all 과 동일)
    float sl = 0, sm = 0;
    for (int k = 3; k < 128; k++) { float q = cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k] + 1e-3f; sl += logf(q); sm += q; }
    float flat = sl / 125.0f - logf(sm / 125.0f);
    float mx = -1, rs = 0; int dom = 0;
    for (int k = 8; k < 48; k++) { float q = cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k] + 1e-3f; rs += q; if (q > mx) { mx = q; dom = k - 8; } }
    float pk = logf(mx / (rs / 40.0f));
    float hi = 0, lo = 0;
    for (int k = 64; k < 224; k++) hi += cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k];
    for (int k = 3; k < 64; k++)   lo += cm_re[k] * cm_re[k] + cm_im[k] * cm_im[k];
    cm_sx[cm_pos][0] = flat; cm_sx[cm_pos][1] = (float)dom; cm_sx[cm_pos][2] = pk; cm_sx[cm_pos][3] = logf((hi + 1e-3f) / (lo + 1e-3f));
  }
  cm_pos = (cm_pos + 1) % CM_NF;
  if (cm_count < CM_NF) cm_count++;
}

// 최근 2초가 아기 울음일 확률. 프레임이 아직 부족하면 -1
static inline float cm_cry_prob() {
  if (cm_count < CM_NF) return -1.0f;
  static float tot[CM_NF];
  float f[CM_D];
  for (int b = 0; b < 2 * CM_NB; b++) f[b] = 0.0f;
  for (int t = 0; t < CM_NF; t++) {
    const float* e = cm_ring[(cm_pos + t) % CM_NF];   // 오래된 것부터 순서대로
    float s = 0; for (int b = 0; b < CM_NB; b++) s += e[b];
    tot[t] = s / CM_NB;
  }
  for (int b = 0; b < CM_NB; b++) {   // 밴드별 평균
    float s = 0; for (int t = 0; t < CM_NF; t++) s += cm_ring[(cm_pos + t) % CM_NF][b] - tot[t];
    f[b] = s / CM_NF;
  }
  for (int b = 0; b < CM_NB; b++) {   // 밴드별 표준편차
    float s = 0; for (int t = 0; t < CM_NF; t++) { float d = cm_ring[(cm_pos + t) % CM_NF][b] - tot[t] - f[b]; s += d * d; }
    f[CM_NB + b] = sqrtf(s / CM_NF);
  }
  float m = 0; for (int t = 0; t < CM_NF; t++) m += tot[t]; m /= CM_NF;
  float v = 0; for (int t = 0; t < CM_NF; t++) v += (tot[t] - m) * (tot[t] - m);
  f[2 * CM_NB] = sqrtf(v / CM_NF);
  float a = 0; for (int t = 1; t < CM_NF; t++) a += fabsf(tot[t] - tot[t - 1]);
  f[2 * CM_NB + 1] = a / (CM_NF - 1);
  // v3 추가 특징
  for (int b = 0; b < CM_NB; b++) {   // 밴드별 시간 변화량
    float s = 0;
    for (int t = 1; t < CM_NF; t++) s += fabsf((cm_ring[(cm_pos + t) % CM_NF][b] - tot[t]) - (cm_ring[(cm_pos + t - 1) % CM_NF][b] - tot[t - 1]));
    f[2 * CM_NB + 2 + b] = s / (CM_NF - 1);
  }
  int o = 3 * CM_NB + 2;
  for (int j = 0; j < 4; j++) {
    float s = 0; for (int t = 0; t < CM_NF; t++) s += cm_sx[t][j];
    float mu = s / CM_NF, v2 = 0;
    for (int t = 0; t < CM_NF; t++) { float d = cm_sx[t][j] - mu; v2 += d * d; }
    f[o + j] = mu; f[o + 4 + j] = sqrtf(v2 / CM_NF);
  }
  float vo = 0, tmx = tot[0], tmn = tot[0];
  for (int t = 0; t < CM_NF; t++) { if (cm_sx[t][2] > logf(8.0f)) vo += 1; if (tot[t] > tmx) tmx = tot[t]; if (tot[t] < tmn) tmn = tot[t]; }
  f[o + 8] = vo / CM_NF; f[o + 9] = tmx - tmn;
  // 신경망 3개(앙상블) 평균
  for (int i = 0; i < CM_D; i++) f[i] = (f[i] - CM_MU[i]) / CM_SD[i];
  float psum = 0;
  for (int k = 0; k < CM_K; k++) {
    float out = CM_B2[k];
    for (int h = 0; h < CM_H; h++) {
      float z = CM_B1[k * CM_H + h];
      for (int i = 0; i < CM_D; i++) z += f[i] * CM_W1[(k * CM_D + i) * CM_H + h];
      if (z > 0) out += z * CM_W2[k * CM_H + h];
    }
    psum += 1.0f / (1.0f + expf(-out));
  }
  return psum / CM_K;
}
