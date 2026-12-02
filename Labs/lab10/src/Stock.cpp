#include "../include/Stock.h"
#include <iostream>
#include <iomanip>

Stock::Stock(const std::string& symbol, double initialPrice)
    : symbol(symbol), currentPrice(initialPrice) {
}

Stock::~Stock() {
    // Nothing special needed for cleanup
}

void Stock::setPrice(double newPrice) {
    if (newPrice <= 0) {
        std::cerr << "Error: Price must be positive." << std::endl;
        return;
    }

    currentPrice = newPrice;
    notifyObservers(symbol, currentPrice);
}

double Stock::getCurrentPrice() const {
    return currentPrice;
}

std::string Stock::getSymbol() const {
    return symbol;
}
