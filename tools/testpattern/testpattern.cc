// Static bring-up pattern for checking orientation, colour order and PWM depth.
//
//   white 1px border        -> panel size / edge rows and columns
//   corner squares          -> top-left RED, top-right GREEN,
//                              bottom-left BLUE, bottom-right WHITE
//   "TOP" text at the top   -> rotation and mirroring (text must read normally)
//   four ramps (R, G, B, W) -> colour order and gradient smoothness (pwm-bits), on each panel
//
// Usage: sudo ./testpattern $(../../scripts/matrix_flags.py) [--font=PATH] [--label=TEXT]
// Draws once, then idles until Ctrl-C / SIGTERM.

#include "led-matrix.h"
#include "graphics.h"

#include <csignal>
#include <cstdio>
#include <cstring>
#include <string>
#include <unistd.h>

using rgb_matrix::Canvas;
using rgb_matrix::Color;
using rgb_matrix::Font;
using rgb_matrix::RGBMatrix;

static volatile bool interrupted = false;
static void OnSignal(int) { interrupted = true; }

static void FillRect(Canvas *c, int x0, int y0, int w, int h, const Color &col) {
  for (int y = y0; y < y0 + h; ++y)
    for (int x = x0; x < x0 + w; ++x) c->SetPixel(x, y, col.r, col.g, col.b);
}

int main(int argc, char *argv[]) {
  // Load files BEFORE creating the matrix: creation drops root privileges to
  // the "daemon" user, which cannot read a mode-700 home directory.
  std::string font_path = std::string(FONT_DIR) + "/5x7.bdf";
  std::string label;  // --label=X replaces the bottom size text (used by refresh_sweep.sh)
  for (int i = 1; i < argc; ++i) {
    if (strncmp(argv[i], "--font=", 7) == 0) font_path = argv[i] + 7;
    if (strncmp(argv[i], "--label=", 8) == 0) label = argv[i] + 8;
  }
  Font font;
  if (!font.LoadFont(font_path.c_str())) {
    fprintf(stderr, "Could not load font %s\n", font_path.c_str());
    return 1;
  }

  RGBMatrix::Options opts;
  rgb_matrix::RuntimeOptions runtime;
  RGBMatrix *matrix = RGBMatrix::CreateFromFlags(&argc, &argv, &opts, &runtime);
  if (matrix == nullptr) return 1;

  const int W = matrix->width();
  const int H = matrix->height();
  const Color white(255, 255, 255);

  matrix->Clear();

  // Border.
  rgb_matrix::DrawLine(matrix, 0, 0, W - 1, 0, white);
  rgb_matrix::DrawLine(matrix, 0, H - 1, W - 1, H - 1, white);
  rgb_matrix::DrawLine(matrix, 0, 0, 0, H - 1, white);
  rgb_matrix::DrawLine(matrix, W - 1, 0, W - 1, H - 1, white);

  // Corner squares.
  const int S = 10;
  FillRect(matrix, 2, 2, S, S, Color(255, 0, 0));
  FillRect(matrix, W - 2 - S, 2, S, S, Color(0, 255, 0));
  FillRect(matrix, 2, H - 2 - S, S, S, Color(0, 0, 255));
  FillRect(matrix, W - 2 - S, H - 2 - S, S, S, white);

  // Orientation text.
  const char *top = "TOP";
  const int top_w = 3 * font.CharacterWidth('T');
  rgb_matrix::DrawText(matrix, font, (W - top_w) / 2, 2 + font.baseline(), white, top);

  char size[32];
  snprintf(size, sizeof(size), "%dx%d", W, H);
  if (!label.empty()) snprintf(size, sizeof(size), "%s", label.c_str());
  const int size_w = static_cast<int>(strlen(size)) * font.CharacterWidth('0');
  rgb_matrix::DrawText(matrix, font, (W - size_w) / 2, H - 4, white, size);

  // Gradient ramps: dark on the left, full on the right.
  const int rx0 = 16, rw = W - 32, rh = 5, ry0 = 18;
  const Color ramp_cols[4] = {Color(255, 0, 0), Color(0, 255, 0), Color(0, 0, 255), white};
  // One set of ramps per panel row (parallel chains stack panels vertically), so every
  // physical panel shows its colours and gradients side by side for comparison.
  for (int band = 0; band + ry0 + 4 * (rh + 2) <= H; band += opts.rows) {
    for (int i = 0; i < 4; ++i) {
      for (int x = 0; x < rw; ++x) {
        const int v = x * 255 / (rw - 1);
        const Color c(ramp_cols[i].r * v / 255, ramp_cols[i].g * v / 255, ramp_cols[i].b * v / 255);
        for (int y = 0; y < rh; ++y)
          matrix->SetPixel(rx0 + x, band + ry0 + i * (rh + 2) + y, c.r, c.g, c.b);
      }
    }
  }

  signal(SIGINT, OnSignal);
  signal(SIGTERM, OnSignal);
  while (!interrupted) pause();  // static image: the refresh thread keeps it lit

  matrix->Clear();
  delete matrix;
  return 0;
}
