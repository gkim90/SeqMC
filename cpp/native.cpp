#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <future>
#include <stdexcept>
#include <utility>
#include <vector>

namespace {
using Mask = std::uint64_t;
using Rows = std::array<Mask, 64>;
constexpr Mask bit(int i) { return Mask{1} << i; }
int pop(Mask& s) {
    int i = std::countr_zero(s);
    s &= s - 1;
    return i;
}

struct Graph {
    Mask nodes{};
    Rows row{};
    bool operator==(const Graph&) const = default;
    void link(int x, int y) {
        row[x] |= bit(y);
        row[y] |= bit(x);
    }
    Graph project(Mask keep) const {
        Graph g = *this;
        Mask drop = nodes & ~keep;
        while (drop) {
            int x = pop(drop);
            Mask nb = g.row[x];
            while (nb) {
                int y = pop(nb);
                g.row[y] = (g.row[y] | g.row[x]) & ~(bit(x) | bit(y));
            }
            g.row[x] = 0;
        }
        g.nodes = keep;
        return g;
    }
    bool subset(const Graph& other) const {
        Mask s = nodes;
        while (s) {
            int x = pop(s);
            if (row[x] & ~other.row[x]) return false;
        }
        return true;
    }
};

bool matches(const Graph& g, const Graph& f, const Graph& h) {
    return g.project(f.nodes) == f && g.project(h.nodes) == h;
}

struct Parent {
    Graph g;
    Rows optional{};
    void classify(const Graph& f, const Graph& h) {
        Mask s = g.nodes;
        while (s) {
            int x = pop(s);
            Mask nb = g.row[x] & s;
            while (nb) {
                int y = pop(nb);
                Graph less = g;
                less.row[x] ^= bit(y);
                less.row[y] ^= bit(x);
                if (matches(less, f, h)) {
                    optional[x] |= bit(y);
                    optional[y] |= bit(x);
                }
            }
        }
    }
};
using Solutions = std::vector<Graph>;

// Maintain an antichain. Every graph in a cell has the same vertex mask.
void insert_maximal(Solutions& out, const Graph& g) {
    for (const auto& old : out) if (g.subset(old)) return;
    std::erase_if(out, [&](const Graph& old) { return old.subset(g); });
    out.push_back(g);
}

// Literals 2*i and 2*i+1 mean present and absent. Only edges incident
// to the two exclusive vertices are variables. Common edges are fixed.
struct Solver {
    static constexpr int bridge = 256;
    using Assignment = std::array<signed char, 129>;
    std::array<std::vector<int>, 258> implies;
    std::vector<std::pair<int,int>> conflicts;
    std::vector<int> units;
    Graph base;
    int x, y;
    Mask common;
    const Graph& f;
    const Graph& h;
    Solutions& out;

    Solver(const Parent& p, const Parent& q, const Graph& first,
           const Graph& second, Solutions& result) :
        x(std::countr_zero(p.g.nodes & ~q.g.nodes)),
        y(std::countr_zero(q.g.nodes & ~p.g.nodes)),
        common(p.g.nodes & q.g.nodes), f(first), h(second), out(result) {
        base.nodes = p.g.nodes | q.g.nodes;
        Mask s = common;
        while (s) {
            int i = pop(s);
            base.row[i] = p.g.row[i] & q.g.row[i] & common;
        }
        encode(p, x, 0, 128);
        encode(q, y, 128, 0);
    }

    void clause(int a, int b) {
        implies[a ^ 1].push_back(b);
        implies[b ^ 1].push_back(a);
        if ((a & 1) && (b & 1)) conflicts.emplace_back(a/2, b/2);
    }

    void encode(const Parent& p, int exclusive, int own, int other) {
        Mask s = common;
        while (s) {
            int i = pop(s);
            int a = own + 2*i, b = other + 2*i;
            // Projected spoke = a OR (bridge AND b).
            if (!(p.g.row[exclusive] & bit(i))) {
                units.push_back(a ^ 1);
                clause(bridge ^ 1, b ^ 1);
            } else if (!(p.optional[exclusive] & bit(i))) {
                clause(a, bridge);
                clause(a, b);
            }
            // A common edge outside the intersection can only be
            // supplied by the path through the opposite exclusive node.
            Mask rest = s & ~base.row[i];
            while (rest) {
                int j = pop(rest), c = other + 2*j;
                if (!(p.g.row[i] & bit(j))) clause(b ^ 1, c ^ 1);
                else if (!(p.optional[i] & bit(j))) {
                    units.push_back(b);
                    units.push_back(c);
                }
            }
        }
    }

    void search(Assignment state, std::vector<int> pending) {
        while (!pending.empty()) {
            int lit = pending.back();
            pending.pop_back();
            signed char value = (lit & 1) ? -1 : 1;
            auto& slot = state[lit/2];
            if (slot == -value) return;
            if (slot) continue;
            slot = value;
            const auto& more = implies[lit];
            pending.insert(pending.end(), more.begin(), more.end());
        }
        // Set all unassigned variables true for an upper bound.
        Graph g = base;
        if (state[bridge/2] >= 0) g.link(x, y);
        Mask s = common;
        while (s) {
            int i = pop(s);
            if (state[i] >= 0) g.link(x, i);
            if (state[64+i] >= 0) g.link(y, i);
        }
        for (const auto& old : out) if (g.subset(old)) return;
        for (auto [i,j] : conflicts) {
            if (state[i] >= 0 && state[j] >= 0) {
                search(state, {2*i});
                search(state, {2*i+1});
                return;
            }
        }
        if (matches(g, f, h)) insert_maximal(out, g);
    }
};

using Cell = std::vector<Parent>;
Solutions combine(const Cell& left, const Cell& above, const Graph& f,
                  const Graph& h, unsigned workers) {
    const auto total = left.size() * above.size();
    const auto count = std::min<std::size_t>(workers, total);
    auto run = [&](std::size_t start) {
        Solutions result;
        for (auto k = start; k < total; k += count) {
            Solver solver(left[k/above.size()], above[k%above.size()], f, h, result);
            solver.search({}, std::move(solver.units));
        }
        return result;
    };
    std::vector<std::future<Solutions>> tasks;
    for (std::size_t w=1; w<count; ++w)
        tasks.push_back(std::async(std::launch::async, run, w));
    auto result = run(0);
    for (auto& task : tasks)
        for (const auto& g : task.get()) insert_maximal(result, g);
    return result;
}

std::vector<Graph> prefixes(const Graph& g, Mask common) {
    std::vector<Graph> result;
    Mask rest = g.nodes & ~common;
    while (rest) {
        common |= bit(pop(rest));
        result.push_back(g.project(common));
    }
    return result;
}

Solutions solve(Graph a, Graph b, unsigned workers) {
    if (std::popcount(a.nodes) > std::popcount(b.nodes)) std::swap(a,b);
    Mask common = a.nodes & b.nodes;
    if (a.project(common) != b.project(common)) return {};
    if (a.nodes == common) return {b};
    auto cols = prefixes(b, common);
    std::vector<Cell> previous;
    for (const auto& h : cols) previous.push_back({Parent{h}});
    for (const auto& f : prefixes(a, common)) {
        std::vector<Cell> row;
        row.reserve(cols.size());
        Cell seed{Parent{f}};
        for (std::size_t j=0; j<cols.size(); ++j) {
            const Graph& h = cols[j];
            auto best = combine(j ? row.back() : seed, previous[j], f, h, workers);
            if (best.empty() || (f.nodes == a.nodes && h.nodes == b.nodes)) return best;
            auto& next = row.emplace_back();
            next.reserve(best.size());
            for (const auto& g : best) next.emplace_back(Parent{g}).classify(f,h);
        }
        previous = std::move(row);
    }
    return {};
}

Graph checked(Mask nodes, const std::vector<Mask>& rows) {
    if (rows.size() > 64 || std::bit_width(nodes) > rows.size())
        throw std::invalid_argument("invalid vertex mask");
    Graph g{nodes};
    for (std::size_t i=0; i<rows.size(); ++i) {
        Mask r = rows[i];
        if ((r & ~nodes) || (r & bit(i)) || (r && !(nodes & bit(i))))
            throw std::invalid_argument("invalid adjacency mask");
        g.row[i] = r;
        while (r) if (!(rows[pop(r)] & bit(i)))
            throw std::invalid_argument("asymmetric graph");
    }
    return g;
}
} // namespace

PYBIND11_MODULE(_native, m) {
    m.def("solve", [](Mask u, const std::vector<Mask>& a, Mask v,
                      const std::vector<Mask>& b, unsigned workers) {
        if (workers == 0 || workers > 64 || a.size() != b.size())
            throw std::invalid_argument("invalid dimensions or worker count");
        std::vector<std::vector<Mask>> result;
        for (const auto& g : solve(checked(u,a), checked(v,b), workers))
            result.emplace_back(g.row.begin(), g.row.begin()+a.size());
        return result;
    }, pybind11::call_guard<pybind11::gil_scoped_release>());
}
