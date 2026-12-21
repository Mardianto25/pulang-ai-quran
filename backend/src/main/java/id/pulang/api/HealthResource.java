package id.pulang.api;

import jakarta.annotation.security.PermitAll;
import jakarta.inject.Inject;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import javax.sql.DataSource;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.Map;

@Path("/api/v1/health")
@Produces(MediaType.APPLICATION_JSON)
public class HealthResource {
    @Inject
    DataSource dataSource;

    @GET
    @PermitAll
    public Map<String, String> health() {
        return Map.of("status", "UP", "service", "pulang-api");
    }

    @GET
    @Path("/database")
    @PermitAll
    public Response database() {
        try (Connection connection = dataSource.getConnection();
             Statement statement = connection.createStatement();
             ResultSet result = statement.executeQuery("select 1")) {
            if (result.next() && result.getInt(1) == 1) {
                return Response.ok(Map.of("status", "UP", "database", "connected")).build();
            }
            return Response.status(Response.Status.SERVICE_UNAVAILABLE)
                    .entity(Map.of("status", "DOWN", "database", "query_failed")).build();
        } catch (Exception e) {
            return Response.status(Response.Status.SERVICE_UNAVAILABLE)
                    .entity(Map.of("status", "DOWN", "database", "unavailable")).build();
        }
    }
}
