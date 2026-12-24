"""Reverse-mode autodiff with SGD, Adam, and AdamW optimizers.

Trainable scope is the local policy controller only. This module never reads or
changes hosted model weights, platform prompts, cookies, or account credentials.
"""
from __future__ import annotations
import math
from typing import Iterable

class Value:
    """A scalar in a dynamic computation graph."""
    __slots__ = ("data", "grad", "_prev", "_backward", "label")

    def __init__(self, data: float, _children=(), label: str = ""):
        data = float(data)
        if not math.isfinite(data):
            raise ValueError("AUTODIFF_VALUE_MUST_BE_FINITE")
        self.data = data
        self.grad = 0.0
        self._prev = tuple(_children)
        self._backward = lambda: None
        self.label = label

    @staticmethod
    def _value(other: float | "Value") -> "Value":
        return other if isinstance(other, Value) else Value(other)

    def __add__(self, other: float | "Value") -> "Value":
        other = self._value(other)
        out = Value(self.data + other.data, (self, other))
        def backward():
            self.grad += out.grad
            other.grad += out.grad
        out._backward = backward
        return out
    __radd__ = __add__

    def __neg__(self) -> "Value":
        return self * -1.0

    def __sub__(self, other: float | "Value") -> "Value":
        return self + (-self._value(other))

    def __rsub__(self, other: float | "Value") -> "Value":
        return self._value(other) - self

    def __mul__(self, other: float | "Value") -> "Value":
        other = self._value(other)
        out = Value(self.data * other.data, (self, other))
        def backward():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad
        out._backward = backward
        return out
    __rmul__ = __mul__

    def __truediv__(self, other: float | "Value") -> "Value":
        other = self._value(other)
        if other.data == 0:
            raise ZeroDivisionError("AUTODIFF_DIVISION_BY_ZERO")
        return self * (other ** -1.0)

    def __rtruediv__(self, other: float | "Value") -> "Value":
        return self._value(other) / self

    def __pow__(self, exponent: float) -> "Value":
        exponent = float(exponent)
        if not math.isfinite(exponent):
            raise ValueError("AUTODIFF_EXPONENT_MUST_BE_FINITE")
        if self.data < 0 and not exponent.is_integer():
            raise ValueError("NON_REAL_POWER")
        if self.data == 0 and exponent < 1:
            raise ValueError("SINGULAR_POWER_DERIVATIVE")
        out = Value(self.data ** exponent, (self,))
        def backward():
            if exponent != 0:
                self.grad += exponent * (self.data ** (exponent - 1)) * out.grad
        out._backward = backward
        return out

    def exp(self) -> "Value":
        value = math.exp(self.data)
        out = Value(value, (self,))
        def backward():
            self.grad += value * out.grad
        out._backward = backward
        return out

    def log(self) -> "Value":
        if self.data <= 0:
            raise ValueError("LOG_REQUIRES_POSITIVE_INPUT")
        out = Value(math.log(self.data), (self,))
        def backward():
            self.grad += (1.0 / self.data) * out.grad
        out._backward = backward
        return out

    def tanh(self) -> "Value":
        value = math.tanh(self.data)
        out = Value(value, (self,))
        def backward():
            self.grad += (1.0 - value * value) * out.grad
        out._backward = backward
        return out

    def sigmoid(self) -> "Value":
        if self.data >= 0:
            z = math.exp(-self.data)
            value = 1.0 / (1.0 + z)
        else:
            z = math.exp(self.data)
            value = z / (1.0 + z)
        out = Value(value, (self,))
        def backward():
            self.grad += value * (1.0 - value) * out.grad
        out._backward = backward
        return out

    def backward(self) -> None:
        """Run reverse-mode differentiation from this scalar output."""
        topology: list[Value] = []
        seen: set[int] = set()
        def visit(node: Value):
            if id(node) in seen:
                return
            seen.add(id(node))
            for parent in node._prev:
                visit(parent)
            topology.append(node)
        visit(self)
        for node in topology:
            node.grad = 0.0
        self.grad = 1.0
        for node in reversed(topology):
            node._backward()

    def __repr__(self) -> str:
        return f"Value(data={self.data:.8g}, grad={self.grad:.8g}, label={self.label!r})"


class Optimizer:
    def __init__(self, params: Iterable[Value], lr: float):
        self.params = list(params)
        self.lr = float(lr)
        if not math.isfinite(self.lr) or self.lr <= 0:
            raise ValueError("LEARNING_RATE_MUST_BE_POSITIVE")
    def zero_grad(self) -> None:
        for param in self.params:
            param.grad = 0.0
    def step(self) -> None:
        raise NotImplementedError


class SGD(Optimizer):
    def __init__(self, params, lr: float = 0.05, momentum: float = 0.0):
        super().__init__(params, lr)
        self.momentum = float(momentum)
        if not 0 <= self.momentum < 1:
            raise ValueError("MOMENTUM_MUST_BE_IN_[0,1)")
        self.velocity = [0.0 for _ in self.params]
    def step(self) -> None:
        for index, param in enumerate(self.params):
            self.velocity[index] = self.momentum * self.velocity[index] + param.grad
            param.data -= self.lr * self.velocity[index]


class Adam(Optimizer):
    def __init__(self, params, lr: float = 0.01, beta1: float = 0.9,
                 beta2: float = 0.999, epsilon: float = 1e-8):
        super().__init__(params, lr)
        self.beta1, self.beta2, self.epsilon = map(float, (beta1, beta2, epsilon))
        if not 0 <= self.beta1 < 1 or not 0 <= self.beta2 < 1 or self.epsilon <= 0:
            raise ValueError("INVALID_ADAM_HYPERPARAMETERS")
        self.m = [0.0 for _ in self.params]
        self.v = [0.0 for _ in self.params]
        self.t = 0
    def _moments(self, index: int, grad: float):
        self.m[index] = self.beta1 * self.m[index] + (1 - self.beta1) * grad
        self.v[index] = self.beta2 * self.v[index] + (1 - self.beta2) * grad * grad
        m_hat = self.m[index] / (1 - self.beta1 ** self.t)
        v_hat = self.v[index] / (1 - self.beta2 ** self.t)
        return m_hat, v_hat
    def step(self) -> None:
        self.t += 1
        for index, param in enumerate(self.params):
            m_hat, v_hat = self._moments(index, param.grad)
            param.data -= self.lr * m_hat / (math.sqrt(v_hat) + self.epsilon)


class AdamW(Adam):
    """Adam with decoupled weight decay."""
    def __init__(self, params, lr: float = 0.01, weight_decay: float = 0.01,
                 beta1: float = 0.9, beta2: float = 0.999, epsilon: float = 1e-8):
        super().__init__(params, lr=lr, beta1=beta1, beta2=beta2, epsilon=epsilon)
        self.weight_decay = float(weight_decay)
        if not math.isfinite(self.weight_decay) or self.weight_decay < 0:
            raise ValueError("WEIGHT_DECAY_MUST_BE_NON_NEGATIVE")
    def step(self) -> None:
        self.t += 1
        for index, param in enumerate(self.params):
            param.data *= (1.0 - self.lr * self.weight_decay)
            m_hat, v_hat = self._moments(index, param.grad)
            param.data -= self.lr * m_hat / (math.sqrt(v_hat) + self.epsilon)
