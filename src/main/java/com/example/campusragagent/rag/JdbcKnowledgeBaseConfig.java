package com.example.campusragagent.rag;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import javax.sql.DataSource;

@Configuration
@ConditionalOnProperty(name = "kb.mode", havingValue = "jdbc")
public class JdbcKnowledgeBaseConfig {

    @Bean
    public DataSource kbDataSource(
            @Value("${kb.jdbc.url}") String url,
            @Value("${kb.jdbc.username}") String username,
            @Value("${kb.jdbc.password}") String password,
            @Value("${kb.jdbc.driver-class-name}") String driverClassName
    ) {
        DriverManagerDataSource dataSource = new DriverManagerDataSource();
        dataSource.setUrl(url);
        dataSource.setUsername(username);
        dataSource.setPassword(password);
        dataSource.setDriverClassName(driverClassName);
        return dataSource;
    }

    @Bean
    public JdbcTemplate jdbcTemplate(DataSource kbDataSource) {
        return new JdbcTemplate(kbDataSource);
    }
}
