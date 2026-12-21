package id.pulang.api;

import id.pulang.service.ReflectionService;
import jakarta.annotation.security.RolesAllowed;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Size;
import jakarta.validation.constraints.NotBlank;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.DELETE;
import jakarta.ws.rs.PathParam;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import org.eclipse.microprofile.jwt.JsonWebToken;

@Path("/api/v1/reflections")
@Consumes(MediaType.APPLICATION_JSON)
@Produces(MediaType.APPLICATION_JSON)
public class ReflectionResource {
    @Inject ReflectionService reflectionService;
    @Inject JsonWebToken jwt;

    public record StoryRequest(@NotBlank @Size(min = 10, max = 5000) String story) {}
    public record ApiResponse<T>(boolean success, T data, String code, String message) {}
    public record AuthenticatedUser(String userId, String role) {}

    @jakarta.ws.rs.GET
    @Path("/me")
    @RolesAllowed("authenticated")
    public ApiResponse<AuthenticatedUser> me() {
        return new ApiResponse<>(true,
            new AuthenticatedUser(jwt.getSubject(), jwt.getClaim("role")), null, null);
    }

    @POST
    @RolesAllowed("authenticated")
    public ApiResponse<?> create(@Valid StoryRequest request) {
        var result = reflectionService.create(jwt.getSubject(), request.story());
        if (result == null) {
            return new ApiResponse<>(false, null, "NO_VERIFIED_VERSE",
                "Belum ada ayat dan sumber terverifikasi yang cukup relevan. Silakan coba kembali setelah koleksi ditinjau.");
        }
        return new ApiResponse<>(true, result, null, null);
    }

    @DELETE
    @Path("/{reflectionId}")
    @RolesAllowed("authenticated")
    public ApiResponse<Boolean> delete(@PathParam("reflectionId") String reflectionId) {
        try {
            boolean deleted = reflectionService.deleteReflection(jwt.getSubject(), java.util.UUID.fromString(reflectionId));
            if (!deleted) return new ApiResponse<>(false, false, "NOT_FOUND", "Cerita atau refleksi tidak ditemukan.");
            return new ApiResponse<>(true, true, null, null);
        } catch (IllegalArgumentException e) {
            return new ApiResponse<>(false, false, "INVALID_ID", "ID refleksi tidak valid.");
        }
    }
}
