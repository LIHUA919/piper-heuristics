// Software rasterizer for sampled MuJoCo rigid transforms. No graphics API.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <thread>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float b) const { return {x * b, y * b, z * b}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
  float len() const { return dot(*this); }
  V norm() const { return *this * (1.f / sqrtf(max(1e-20f, len()))); }
};
inline float sq(float x) { return x * x; }
inline float sat(float x) { return min(1.f, max(0.f, x)); }
inline float mmax(float x) { return max(x, 0.f); }
inline float p4(float x) {
  x *= x;
  return x * x;
}
inline float p8(float x) { return sq(p4(x)); }
inline float p16(float x) { return sq(p8(x)); }
struct M {
  float a[12];
  V mul(V p) const {
    return {a[0] * p.x + a[1] * p.y + a[2] * p.z, a[4] * p.x + a[5] * p.y + a[6] * p.z,
            a[8] * p.x + a[9] * p.y + a[10] * p.z};
  }
  V pos(V p) const { return mul(p) + V{a[3], a[7], a[11]}; }
};
struct Vertex {
  V p, n;
};
struct Triangle {
  Vertex v[3];
};
struct Paint {
  V rgb;
  float type;
};
struct Pixel {
  float inv;
  V n;
  int id;
};
struct Cam {
  V o, x, y, z;
  float f, hx, hy;
  V screen(V w) const {
    V p = w - o;
    float d = 1.f / p.dot(z);
    return {hx + p.dot(x) * f * d, hy - p.dot(y) * f * d, d};
  }
  V ortho(V w) const {
    V p = w - o;
    return {hx + p.dot(x) * f, hy + p.dot(y) * f, p.dot(z)};
  }
};
struct Soft {
  int W, H, S, N, quality;
  float span;
  vector<Pixel> pix;
  vector<float> sh;
  vector<Triangle> tris;
  const Paint *pa;
  const V key = V{-.48f, -.48f, .88f}.norm(), fill = V{.61f, -.32f, .56f}.norm(),
          back = V{.37f, .74f, .48f}.norm();
  V off[40];
  Cam c, s;
  unsigned char *out;
  template <bool shadow> inline void tri(int id) {
    auto &t = tris[id];
    V a, b, d;
    if (shadow) {
      if (pa[id].type == 6)
        return;
      a = s.ortho(t.v[0].p);
      b = s.ortho(t.v[1].p);
      d = s.ortho(t.v[2].p);
    } else {
      a = c.screen(t.v[0].p);
      b = c.screen(t.v[1].p);
      d = c.screen(t.v[2].p);
      if (a.z <= 0 || b.z <= 0 || d.z <= 0)
        return;
    }
    int w = shadow ? S : W, h = shadow ? S : H;
    int x0 = max(0, int(ceilf(min(a.x, min(b.x, d.x)))));
    int y0 = max(0, int(ceilf(min(a.y, min(b.y, d.y)))));
    int x1 = min(w - 1, int(floorf(max(a.x, max(b.x, d.x)))));
    int y1 = min(h - 1, int(floorf(max(a.y, max(b.y, d.y)))));
    if (x0 > x1 || y0 > y1)
      return;
    V e = b - a, g = d - a;
    float det = e.x * g.y - e.y * g.x;
    if (fabsf(det) < 1.e-8f)
      return;
    float r = 1 / det, ux = g.y * r, uy = -g.x * r, vx = -e.y * r, vy = e.x * r;
    for (int y = y0; y <= y1; y++) {
      float ry = y - a.y, du = ry * uy, dv = ry * vy;
      for (int x = x0; x <= x1; x++) {
        float rx = x - a.x, u = du + rx * ux, v = dv + rx * vx;
        if (min(u, v) < -0.00004f || u + v > 1.00004f)
          continue;
        int at = y * w + x;
        float z = a.z + u * e.z + v * g.z;
        if (shadow) {
          if (sh[at] < z)
            sh[at] = z;
        } else if (z > pix[at].inv) {
          float A = a.z * (1 - u - v), B = b.z * u, C = d.z * v;
          V n = t.v[0].n * A + t.v[1].n * B + t.v[2].n * C;
          pix[at] = {z, n.norm(), id};
        }
      }
    }
  }
  inline float readsh(float u, float v) const {
    int x = int(u + .5f), y = int(v + .5f);
    if (unsigned(x) >= unsigned(S) || unsigned(y) >= unsigned(S))
      return -2;
    return sh[y * S + x];
  }
  inline float shadow(V pos, V n, float diffuse) const {
    V t = s.ortho(pos);
    if (t.x < 1 || t.x > S - 2 || t.y < 1 || t.y > S - 2)
      return 0;
    float bias = .00021f + (.34f + 1.10f * (1 - diffuse)) / s.f;
    float base = t.z + bias, front = readsh(t.x, t.y) - base;
    float dist = mmax(front), count = (front > 0);
    for (int i = 0; i < 10; i++) {
      float r = (.0009f + .0008f * i * i) * s.f;
      float a = readsh(t.x + r * off[i].x, t.y + r * off[i].y) - base;
      if (a > r / s.f * (.25f + 1.35f * (1 - diffuse))) {
        dist += a;
        count++;
      }
    }
    if (!count)
      return 0;
    float rad = min(.095f, .23f * dist / count) * s.f + 1.f;
    int k = quality ? 32 : 14;
    float shade = 0;
    for (int i = 0; i < k; i++) {
      float r = rad * off[i].z;
      float dz = readsh(t.x + r * off[i].x, t.y + r * off[i].y) - base;
      shade += sat((dz - (1 - diffuse) * 1.18f * r / s.f) * 2000);
    }
    return shade / k;
  }
  inline float ao(int x, int y, V ray, V n, float depth, float pixel) const {
    float a = 0;
    int K = quality ? 16 : 10;
    for (int j = 0; j < K; j++) {
      float r = (.0009f + .030f * sq((j + .5f) / K)) / pixel + .5f;
      int u = int(x + .5f + off[j].x * r), v = int(y + .5f + off[j].y * r);
      if (unsigned(u) >= unsigned(W) || unsigned(v) >= unsigned(H))
        continue;
      float iz = pix[v * W + u].inv;
      if (iz == 0)
        continue;
      float d = 1 / iz;
      if (fabsf(d - depth) > .064f)
        continue;
      V diff = ray * (d - depth) + (c.x * float(u - x) - c.y * float(v - y)) * (d / c.f);
      float l = diff.len();
      a += mmax((diff.dot(n) - .00008f) * (.98f / sqrtf(1.e-10f + l))) / (1 + 1800.f * l);
    }
    return max(.36f, 1 - a * (1.44f / K));
  }
  static inline float line(float a, float period, float w) {
    float t = a / period;
    return sat(1.12f - fabsf(t - roundf(t)) * period / w);
  }
  static inline unsigned char quant(float a) {
    if (a > 235)
      a = 235 + (a - 235) / (1 + .05f * (a - 235));
    return (unsigned char)min(255.f, max(0.f, a + .5f));
  }
  void rows(int y0, int y1) {
    for (int y = y0; y < y1; y++) {
      V d0 = c.z - c.y * ((y - c.hy) / c.f);
      for (int x = 0; x < W; x++) {
        int i = y * W + x;
        Pixel p = pix[i];
        float u = (x - c.hx) / c.f;
        V ray = d0 + c.x * u;
        float depth = p.inv > 0 ? 1.f / p.inv : 1.e4f;
        V pos = c.o + ray * depth, n = p.n, rgb;
        float type;
        if (!p.inv) {
          depth = -c.o.z / min(ray.z, -.00001f);
          pos = c.o + ray * depth;
          n = {0, 0, 1};
          type = 4;
          if (fabsf(pos.y) > .45f || fabsf(pos.x) > .78f || ray.z >= 0) {
            float g = sat(1.04f - .88f * float(y) / H - .39f * sq((x - c.hx) / c.hx));
            V sky = V{11, 17, 26} + V{27, 37, 52} * g;
            out[3 * i] = quant(sky.x);
            out[3 * i + 1] = quant(sky.y);
            out[3 * i + 2] = quant(sky.z);
            continue;
          }
          float foot = depth / c.f;
          float gx = line(pos.x, .025f, .000105f + foot * 1.1f);
          float gy = line(pos.y, .025f, .000105f + foot * 1.1f);
          float crossx = line(pos.x, .1f, .00024f + foot * .82f),
                crossy = line(pos.y, .1f, .00024f + foot * .82f);
          float grid =
              max(gx, gy) * (5 + .0016f / (foot + .0005f)) +
              20 * max(crossx * line(pos.y, .1f, .004f), crossy * line(pos.x, .1f, .004f));
          float light = max(.0f, 1.f - 1.18f * (sq(pos.x) + sq(pos.y + .04f)));
          rgb = V{22, 31, 45} + V{26, 31, 36} * light + V{.85f, .92f, 1.f} * grid;
          if (fabsf(pos.y) > .44f || fabsf(pos.x) > .77f)
            rgb = V{22, 31, 43};
        } else {
          rgb = pa[p.id].rgb;
          type = pa[p.id].type;
        }
        V eye = ray.norm() * (-1.f);
        if (n.dot(eye) < 0)
          n = n * (-1.f);
        float d = mmax(n.dot(key)), f = mmax(n.dot(fill)), b = mmax(n.dot(back));
        float vis = 1 - shadow(pos, n, d), amb = ao(x, y, ray, n, depth, depth / c.f);
        float fres = p4(1 - sat(n.dot(eye)));
        float soft = .47f + .125f * n.z + .38f * d * vis + .12f * f + .12f * b;
        if (type == 4)
          soft *= .96f;
        V color = rgb * V{soft * .993f + .042f * d * vis, soft, soft + .046f * b + .026f};
        V refl = n * (2 * n.dot(eye)) - eye;
        float K = mmax(refl.dot(key)), F = mmax(refl.dot(fill)), B = mmax(refl.dot(back));
        float shine = type == 4
                          ? .08f
                          : (type == 6 ? 0 : (type == 3 ? 1.55f : (type == 1 ? .86f : .52f)));
        float strip = p16(sat(1.f - 3.1f * sq(refl.z - .31f))) * p4(mmax(-refl.x));
        float strip2 = p8(sat(1.f - 6.f * sq(refl.x - .35f))) * mmax(refl.y);
        float bloom = shine * (9 * p4(K) + 38 * p16(K) * vis + 15 * p8(F) + 20 * p8(B) +
                               44 * strip + 32 * strip2);
        color = color + V{1, .988f, .98f} * bloom +
                V{.8f, .94f, 1.12f} * (shine * (fres * 54 + 22 * b * b * b));
        color = color * amb;
        float vignette = 1 - .09f * (sq((x - c.hx) / c.hx) + sq((y - c.hy) / c.hy));
        color = color * vignette;
        out[3 * i] = quant(color.x);
        out[3 * i + 1] = quant(color.y);
        out[3 * i + 2] = quant(color.z);
      }
    }
  }
  void draw(int w, int h, int ss, int q, int threads, int num, const Triangle *src,
            const int *ids, const Paint *clr, const M *pose, const float *cam,
            unsigned char *dest) {
    W = w;
    H = h;
    S = ss;
    quality = q;
    N = num;
    pa = clr;
    out = dest;
    for (int j = 0; j < 40; j++)
      off[j] = {cosf(j * 2.3999632f), sinf(j * 2.3999632f), sqrtf(fmodf(.755f * (j + 1), 1.f))};
    float az = cam[3] * .01745329252f, el = cam[4] * .01745329252f;
    V center = {cam[0], cam[1], cam[2]},
      fw = {-sinf(az) * cosf(el), cosf(az) * cosf(el), -sinf(el)}, rt = {cosf(az), sinf(az), 0},
      up = rt.cross(fw);
    span = cam[5];
    c = {center - fw * cam[6], rt, up, fw, H * cam[6] / span, (W - 1) * .5f, (H - 1) * .5f};
    V sR = V{0, 0, 1}.cross(key).norm();
    s = {center,
         sR,
         key.cross(sR),
         key,
         S / min(1.96f, max(.35f, span * W / H * 1.62f)),
         (S - 1) * .5f,
         (S - 1) * .5f};
    tris.resize(num);
    for (int i = 0; i < num; i++) {
      const M &m = pose[ids[i]];
      for (int j = 0; j < 3; j++) {
        auto &v = src[i].v[j];
        tris[i].v[j] = {m.pos(v.p), m.mul(v.n)};
      }
    }
    auto light = [&]() {
      sh.assign(S * S, -1.e9f);
      for (int i = 0; i < num; i++)
        tri<true>(i);
    };
    auto camera = [&]() {
      pix.assign(W * H, {});
      for (int i = 0; i < num; i++)
        tri<false>(i);
    };
    if (threads > 1) {
      thread t(light);
      camera();
      t.join();
    } else {
      light();
      camera();
    }
    vector<thread> pool;
    for (int j = 1; j < threads; j++)
      pool.emplace_back([this, j, threads]() { rows(H * j / threads, H * (j + 1) / threads); });
    rows(0, H / threads);
    for (auto &t : pool)
      t.join();
  }
};
extern "C" void render(int w, int h, int S, int q, int threads, int num, const Triangle *mesh,
                       const int *ids, const Paint *materials, const M *pose, const float *cam,
                       unsigned char *buffer) {
  static Soft s;
  s.draw(w, h, S, q, min(4, max(1, threads)), num, mesh, ids, materials, pose, cam, buffer);
}
