# Builds against the rpi-rgb-led-matrix checkout on the Pi.
RGB_LIB_DISTRIBUTION ?= $(HOME)/rpi-rgb-led-matrix
RGB_INCDIR = $(RGB_LIB_DISTRIBUTION)/include
RGB_LIBDIR = $(RGB_LIB_DISTRIBUTION)/lib
FONT_DIR ?= $(RGB_LIB_DISTRIBUTION)/fonts

CXXFLAGS ?= -O2 -Wall
CXXFLAGS += -I$(RGB_INCDIR) -DFONT_DIR=\"$(FONT_DIR)\"
LDFLAGS += -L$(RGB_LIBDIR) -lrgbmatrix -lrt -lm -lpthread

testpattern: testpattern.cc $(RGB_LIBDIR)/librgbmatrix.a
	$(CXX) $(CXXFLAGS) $< -o $@ $(LDFLAGS)

clean:
	rm -f testpattern

.PHONY: clean
