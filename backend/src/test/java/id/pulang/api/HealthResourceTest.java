package id.pulang.api;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class HealthResourceTest {

    @Test
    void returnsServiceHealth() {
        var response = new HealthResource().health();

        assertEquals("UP", response.get("status"));
        assertEquals("pulang-api", response.get("service"));
    }
}
